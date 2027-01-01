"""Synthetic journal, migration, slot isolation and cache regression tests."""
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "knowledge-base/tools"))
import character_journal as journal
import guild_quests as guild


def batch(size,base=1):
    return tuple(guild.demo_row(base+i,10) for i in range(size))


def lists(t=83,s=27):
    return guild.Lists(guild.fit(batch(t),100),guild.fit(batch(s,201),30))


def fixture(data,rev=1,owner=None,pages=guild.FLAT):
    raw = guild.PAGES.pack(*pages)+data.body()[8:]
    return journal.encode(journal.Page(journal.GUILD,owner or PLAYER,0,rev,raw))


PLAYER = journal.Identity(1,bytes(range(1,25)))


class BankTests(unittest.TestCase):
    def test_literal_fixture(self):
        report = json.loads((ROOT / "knowledge-base/formats/example.json").read_text(encoding="utf8"))
        self.assertEqual(json.loads(json.dumps(guild.example())),report)
        self.assertEqual(report["checksums"],["03572CBE","E7402E39"])
        self.assertEqual(report["counts"],[3,13])

    def test_byte_offsets(self):
        raw = fixture(lists(),0x8293)
        self.assertEqual(len(raw),39568)
        self.assertEqual(raw[:12],b"VGQ1\x93\x82\x00\x00\x01\x00\x00\x00")
        self.assertEqual(raw[12:36],PLAYER.name)
        self.assertEqual(raw[40:44],b"GNQ2")
        self.assertEqual(int.from_bytes(raw[44:48],"little"),0xCDAEB1B8)
        self.assertEqual(raw[48:48+304],guild.demo_row(1,10))
        self.assertEqual(raw[0x76F0:0x7820],guild.demo_row(201,10))
        value = 0x811C9DC5
        for i,octet in enumerate(raw):
            if i not in (36,37,38,39):
                value = ((value ^ octet)*0x1000193) % (1<<32)
        self.assertEqual(value,struct.unpack_from("<I",raw,36)[0])

    def test_corruption_and_short_reads(self):
        raw = fixture(lists())
        self.assertEqual(journal.select(None,journal.GUILD,PLAYER).revision,0)
        for bad in (b"",raw[:1],raw[:39],raw[:-1],bytes(len(raw))):
            with self.assertRaises(journal.Invalid):
                journal.select(bad,journal.GUILD,PLAYER)
        for index in (0,4,8,12,35,36,39,40,48,304,0x76F0,len(raw)-1):
            broken = raw[:index]+bytes([raw[index]^0x80])+raw[index+1:]
            with self.assertRaises(journal.Invalid):
                journal.select(broken,journal.GUILD,PLAYER)
            self.assertEqual(journal.select(broken+raw,journal.GUILD,PLAYER).bank,1)
            self.assertEqual(journal.select(raw+broken,journal.GUILD,PLAYER).bank,0)
        self.assertEqual(journal.checksum(raw),journal.checksum(raw[:36]+bytes(4)+raw[40:]))

    def test_latest_wrap_half_range_and_stale_editor(self):
        data = lists()
        for a,b,winner in [(1,2,1),(2,2,0),(4,2,0),(0xFFFFFFFF,1,1),(1,0x80000001,0)]:
            image = fixture(data,a)+fixture(data,b)
            page = journal.select(image,journal.GUILD,PLAYER)
            self.assertEqual(page.bank,winner)
            update = journal.plan(image,page,data.body())
            changed = update.preview()
            self.assertEqual(update.page.bank,1-winner)
            self.assertEqual(changed[winner*39568:(winner+1)*39568],image[winner*39568:(winner+1)*39568])
            with self.assertRaises(journal.Invalid):
                journal.plan(changed,page,data.body())
            with self.assertRaises(journal.Invalid):
                update.verify(changed[:-1])
        image = fixture(data,0xFFFFFFFF)
        selected = journal.select(image,journal.GUILD,PLAYER)
        self.assertEqual(journal.plan(image,selected,data.body()).page.revision,1)
        with self.assertRaises(journal.Invalid):
            journal.plan(image*2+b"extra",selected,data.body())

    def test_slot_name_and_authorized_rename(self):
        data = lists()
        prior = fixture(data)
        new = journal.Identity(PLAYER.slot,b"X"*24)
        for who in (new,journal.Identity(0,PLAYER.name),journal.Identity(2,PLAYER.name)):
            with self.assertRaises(journal.Invalid):
                journal.select(prior,journal.GUILD,who)
        with self.assertRaises(journal.Invalid):
            journal.select(prior,journal.GUILD,journal.Identity(0,new.name),PLAYER.name)
        selected = journal.select(prior,journal.GUILD,new,PLAYER.name)
        self.assertTrue(selected.renamed)
        result = journal.plan(prior,selected,data.body(),PLAYER.name).preview()
        self.assertEqual(journal.select(result,journal.GUILD,new).revision,2)
        with self.assertRaises(journal.Invalid):
            journal.Identity(3,new.name)

    def test_latest_invalid_marker_does_not_rewind(self):
        data = lists()
        for pages in [(2,0),(0,3),(guild.FLAT[0],0)]:
            image = fixture(data)+fixture(data,2,pages=pages)
            self.assertEqual(journal.select(image,journal.GUILD,PLAYER).revision,2)
            with self.assertRaises(journal.Invalid):
                guild.load(image,PLAYER,data.prefix())


class GuildTests(unittest.TestCase):
    def test_all_six_legacy_page_combinations(self):
        data = lists()
        for i in range(2):
            for j in range(3):
                live = guild.Lists(data.temporary[50*i:50*i+50],data.registered[10*j:10*j+10])
                # Stale page numbers require a full occupied-row comparison.
                image = fixture(data,10,pages=(1-i,(j+1)%3))
                state = guild.load(image,PLAYER,live)
                self.assertTrue(state.migration)
                self.assertEqual(state.lists.counts,data.counts)
                for source,merged in zip(live.groups,state.lists.groups):
                    rows = guild.present(source)
                    self.assertEqual(merged[:len(rows)],rows)
                write,prefix = guild.prepare(image,state.page,state.lists)
                reload = guild.load(write.preview(),PLAYER,prefix)
                self.assertFalse(reload.migration)
                self.assertEqual(reload.lists,state.lists)

    def test_prefix_progress_and_fallback(self):
        data = lists()
        image = fixture(data)
        live = guild.native(data.temporary[:50],batch(10,217))
        advanced = guild.demo_row(220,89)
        live = guild.native(live.temporary,live.registered[:3]+(advanced,)+live.registered[4:])
        loaded = guild.load(image,PLAYER,live)
        self.assertEqual(loaded.lists.registered[19],advanced)
        self.assertEqual(loaded.lists.registered[:10],data.registered[:10])
        self.assertTrue(loaded.dirty)
        unknown = guild.native(live.temporary,batch(10,501))
        loaded = guild.load(image,PLAYER,unknown)
        self.assertEqual(loaded.lists.registered[:10],unknown.registered)
        self.assertEqual(loaded.lists.registered[10:],data.registered[10:])

    def test_selections_and_rejections(self):
        data = lists(100,27)
        changed = data.submit((99,31,64),promote=True)
        self.assertEqual(changed.registered[27:],tuple(data.temporary[i] for i in (31,64,99)))
        self.assertEqual(changed.counts,(97,30))
        self.assertEqual(data.submit((0,26),registered=True).counts,(100,25))
        for args in [(),(100,),(-1,),(3,3),(0,1,2,3)]:
            with self.assertRaises(journal.Invalid):
                data.submit(args,promote=True)
        with self.assertRaises(journal.Invalid):
            data.submit((1,),registered=True,promote=True)
        overlap = guild.Lists(data.temporary,(data.temporary[0],)+data.registered[1:])
        with self.assertRaises(journal.Invalid):
            overlap.validate_for_edit()
        self.assertEqual(data.counts,(100,27))

    def test_every_counter_size(self):
        cache = [0x4000+i*296 for i in range(10)]
        for n in range(11,31):
            data = lists(0,n)
            visible = []
            for page in range((n+7)//8):
                p = guild.project(data,page,revision=3,live=data.prefix(),cache_pointers=cache)
                self.assertEqual(len(p.indices),10)
                self.assertTrue(all(0 <= i < n for i in p.indices))
                visible.extend(p.indices[:p.visible])
                self.assertEqual(p.packed,(n<<16)|(page<<8)|p.visible)
            self.assertEqual(visible,list(range(n)))
            self.assertEqual(guild.project(data,999,revision=3,live=data.prefix(),cache_pointers=cache).number,0)
        for size,rev,physical,addresses in [(10,1,10,cache),(11,0,10,cache),(11,1,9,cache),(11,1,10,cache[:-1]),
                                             (11,1,10,cache[:-1]+[4])]:
            with self.assertRaises(journal.Invalid):
                guild.project(lists(0,size),0,revision=rev,live=guild.native((),batch(physical)),
                              cache_pointers=addresses)


class DressTests(unittest.TestCase):
    def test_all_weapon_kinds_and_v2_priority(self):
        data = bytearray(1124)
        for i in range(14):
            data[i*14+10:i*14+14] = struct.pack("<HBB",i,i+7,1)
        raw = journal.encode(journal.Page(journal.OLD_OUTFIT,PLAYER,0,5,bytes(data)))
        old = journal.styles(None,PLAYER,raw)
        for i in range(14):
            self.assertEqual(journal.weapon(old,i,i+7),i)
            self.assertIsNone(journal.weapon(old,i,(i+1)%14+7))
        fresh = journal.plan(None,old,old.body,legacy=raw).preview()
        self.assertEqual(len(fresh),5164)
        self.assertEqual(journal.styles(fresh,PLAYER,b"bad").revision,6)
        with self.assertRaises(journal.Invalid):
            journal.styles(bytes(5164),PLAYER,raw)
        with self.assertRaises(journal.Invalid):
            journal.plan(raw,journal.select(raw,journal.OLD_OUTFIT,PLAYER),bytes(data))


if __name__ == "__main__":
    unittest.main()
