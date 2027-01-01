"""Check the Japanese linked search and composition policies against a local catalog."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

from linked_model import Guest, profiles
from native_index import ROOT, require
from replay_native import ARENA, RETURN, STACK, u32

TOOLS = ROOT.parent/"equipment/layered-equipment/tools"
RULES = json.loads((TOOLS/"pinyin-rules.json").read_text(encoding="utf8"))
ENTRY, EDITOR, TEXT, OUTPUT = (ARENA+n for n in (0x1000,0x2000,0x3000,0x4000))
ORDER = ARENA+0x6000
SIZES = {"completePinyin":40886,"ArmorPinyin":2030,"WeaponPinyin":5566,
         "tones":3216,"characters":13632,"searchRows":2030}


def table_check(data):
    h = 2166136261
    for b in data:
        h = (h^b)*16777619 & 0xffffffff
    return h


def match(initials,spelling,query):
    if initials.startswith(query):
        return True
    if len(query)<2:
        return False
    for i,c in enumerate(spelling):
        if c.isupper() and (not i or len(query)>=3) and c==query[0]:
            candidate = spelling[i:i+len(query)].upper()
            if len(query)==len(candidate) and all(a==b or (a,b)==("V","U")
                                                    for a,b in zip(candidate,query)):
                return True
    return False


def unpack_key(n):
    s = ""
    while n:
        n,k = divmod(n,27)
        require(1<=k<=26,"Invalid base-27 syllable")
        s = chr(64+k)+s
    require(1<=len(s)<=6,"Syllable length")
    return s


def segment(letters,book):
    """Select the fewest parts. On a tie prefer the longer first part."""
    ways = {0:()}
    for end in range(1,len(letters)+1):
        items = [ways[i]+(letters[i:end],) for i in range(max(0,end-6),end)
                 if i in ways and letters[i:end] in book]
        if items:
            ways[end] = min(items,key=lambda x:(len(x),tuple(-len(w) for w in x)))
    return ways.get(len(letters),())


class Keyboard(Guest):
    def __init__(self,pin,blob):
        super().__init__(pin,blob)
        require(self.region=="jpn","The two phonetic indices belong to Japan")
        self.tables = {}
        for name,size in SIZES.items():
            self.tables[name] = self.find(lambda k:k.endswith(str(len(name))+name+"E"),size=size)
        self.search = self.find("ChineseRows5")
        self.compose = self.find("EditSyllable5")

    def read_table(self,name):
        return self.get(self.tables[name],SIZES[name])

    def change(self,name):
        p = self.tables[name]
        self.put(p,bytes([self.word(p,1)^1]))

    def invoke(self,pc,args,extra,limit):
        # These two leaf harnesses need no services. Bound instruction count
        # rather than starting an OS watchdog thread for every catalog row.
        a,c = self.a,self.cpu
        c.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,reg in enumerate(self.regs):
            c.reg_write(reg,args[i] if i<4 else 0)
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,RETURN)
        self.put(STACK,u32(extra))
        c.emu_start(pc,RETURN,count=limit)
        require(c.reg_read(a.UC_ARM_REG_PC)==RETURN and c.reg_read(a.UC_ARM_REG_SP)==STACK,
                "Unfinished keyboard policy")
        self.calls += 1
        return c.reg_read(self.regs[0])

    def rows(self,key,start,end,weapon):
        require(len(key)<=14 and 0<=start<=end<=2783,"Search arguments")
        self.put(TEXT,(key+"\0").encode("utf-16le"))
        n = self.invoke(self.search,(TEXT,start,end,ORDER),int(weapon),12000000)
        require(n<=min(1015,end-start),"Result exceeds catalog")
        return struct.unpack("<%dH"%n,self.get(self.tables["searchRows"],2*n))

    def convert(self,text,back=False,cursor=None,kind=0,locked=False):
        if cursor is None:
            cursor = len(text)
        require(len(text)<=29 and 0<=cursor<=30,"Input length")
        self.put(ENTRY,struct.pack("<8I",0,0,EDITOR,TEXT,28,len(text),cursor,kind))
        self.put(EDITOR+0x2c,bytes([locked]))
        self.put(TEXT,(text+"\0").encode("utf-16le"))
        self.put(OUTPUT-4,b"\x55"*80)
        ok = self.invoke(self.compose,(ENTRY,int(back),OUTPUT,OUTPUT+64),OUTPUT+68,1000000)
        require(self.get(OUTPUT-4,4)==b"\x55"*4 and self.get(OUTPUT+58,6)==b"\x55"*6 and
                self.get(OUTPUT+72,4)==b"\x55"*4,"Composition overflow")
        if not ok:
            require(self.get(OUTPUT+64,8)==b"\x55"*8,"Failed edit committed")
            return None
        n,pos = self.word(OUTPUT+64),self.word(OUTPUT+68)
        require(pos<=n<=28 and self.word(OUTPUT+n*2,2)==0,"Missing terminator")
        return self.get(OUTPUT,n*2).decode("utf-16le"),pos


def reference(path):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest()==RULES["catalog"],"Expected the base catalog")
    sys.path.insert(0,str(TOOLS))
    try:
        from full_pinyin import entries
    finally:
        sys.path.pop(0)
    s = data.decode("utf8")
    rows = entries(s,RULES)
    orders = []
    for sex in (0,1):
        table = s.split("armorOrder%d[] = {"%sex)[1].split("};")[0]
        orders.append(list(map(int,re.findall(r"\d+",table))))
    require([len(a) for a in orders]==[933,935],"Armor order sizes")
    return rows,orders


def tables(m,rows):
    raw = {k:m.read_table(k) for k in SIZES}
    require(table_check(raw["completePinyin"]+raw["ArmorPinyin"]+raw["WeaponPinyin"])==RULES["search_word"]
            and table_check(raw["tones"]+raw["characters"])==RULES["compose_word"],"Index checksum")
    require(all(m.run(m.find(n),limit=2000000)==1 for n in ("SyllablesReady5","SpellingReady5")),
            "First-use health checks")
    spellings = {}
    for label in ("Armor","Weapon"):
        index = struct.unpack("<%dH"%len(rows[label]),raw[label+"Pinyin"])
        pool = raw["completePinyin"]
        words = [pool[v:pool.index(0,v)].decode("ascii") for v in index]
        require(all("".join(c for c in s if c.isupper())==initial
                    for s,(initial,_) in zip(words,rows[label])),"Conflicting initials")
        spellings[label] = words
    book = {}
    last = cursor = 0
    chars = raw["characters"].decode("utf-16le")
    for key,base,n in struct.iter_unpack("<IHH",raw["tones"]):
        require(last<key and base==cursor and n and base+n<=len(chars),"Invalid candidate span")
        book[unpack_key(key)] = chars[base:base+n]
        cursor += n
        last = key
    require(len(book)==402 and cursor==len(chars),"Candidate index size")
    return book,spellings


def compose(m,book,counts):
    for key,values in book.items():
        # The first selection writes a single character. Repeating the
        # command with the returned text advances through the same candidate list.
        result = m.convert(key.lower())
        for index,want in enumerate(values):
            require(result==(want,1),"Candidate "+key+" "+str(index))
            result = m.convert(want)
            counts["candidate_rows"] += 1
        require(result==(values[0],1) and m.convert(values[0],True)==(values[-1],1)
                and m.convert(key,True)==(values[-1],1),"Wrap or first reverse choice")
        counts["syllables"] += 1
    for key in ("XIANGANG","XIAN","XIONGHUOLONG","NIHAO","CHANGAN","LV","NVE","MA"*14):
        parts = segment(key,book)
        require(bool(parts),"Segmentation fixture")
        text = "".join(book[s][0] for s in parts)
        require(m.convert(key)==(text,len(text)),"Phrase segmentation")
        if len(key)<26:
            require(m.convert("1"+key+"!",cursor=len(key)+1)==("1"+text+"!",1+len(text)),
                    "Cursor changed an unrelated suffix")
            wide = "".join(chr(ord(c)+0xfee0) for c in key)
            require(m.convert(wide)==(text,len(text)) and
                    m.convert(key.replace("V","\u00fc"))==(text,len(text)),"Letter normalization")
        counts["phrases"] += 1
    for text,kw in (("",{}),("MA",{"cursor":0}),("MA",{"cursor":3}),("MA",{"kind":2}),
                    ("MA",{"locked":True}),("MA1",{}),("ZZZZZZ",{}),("A"*29,{})):
        require(m.convert(text,**kw) is None,"Unexpected composition")
        counts["rejected_edits"] += 1


def search(m,rows,orders,spellings,counts):
    for label in ("Armor","Weapon"):
        weapon = label=="Weapon"
        source = rows[label]
        m.put(ORDER,struct.pack("<%dH"%len(source),*range(len(source))))
        for i,(init,han) in enumerate(source):
            key = spellings[label][i][:14].upper()
            tests = {init,key,key[:4]}
            if han:
                tests.add(han[0])
            if "V" in key[1:]:
                tests.add(key.replace("V","U"))
            for q in sorted(tests):
                require(m.rows(q,i,i+1,weapon)==(i,),"Missing "+label+" entry "+str(i))
                counts["individual"] += 1
        counts[label] = len(source)
        for order in ([list(range(len(source)))] if weapon else orders):
            m.put(ORDER,struct.pack("<%dH"%len(order),*order))
            for q in ("H","XI","HUO","LONG","XHL","LD","YZZ","XIONGHUOLONG",
                      "HUOLONG","YINGZHIZHU","LV","LU","NORESULTXYZ"):
                for start in range(0,len(order),512):
                    end = min(start+512,len(order))
                    expect = tuple(i for i in range(start,end)
                                   if match(source[order[i]][0],spellings[label][order[i]],q))
                    got = m.rows(q,start,end,weapon)
                    require(got==expect,"Search membership or order "+label+" "+q)
                    counts["ordered_ranges"] += 1
    require(not m.rows("X",1,1,True) and not m.rows("",0,1,True)
            and not m.rows("A",0,1016,True),"Bad range or key accepted")
    counts["rejected_searches"] = 3


def failures(pin,blob,rows,orders,counts):
    order = orders[0]
    s = "XIONGHUOLONG"
    for table in ("completePinyin","ArmorPinyin","WeaponPinyin","tones","characters"):
        m = Keyboard(pin,blob)
        m.change(table)
        m.put(ORDER,struct.pack("<%dH"%len(order),*order))
        damaged = table in ("tones","characters")
        for _ in range(2):
            require(m.run(m.find("SpellingReady5"),limit=2000000)==damaged and
                    m.run(m.find("SyllablesReady5"),limit=2000000)!=damaged,"Index fault propagation")
        for q in ("XHL",s):
            expect = tuple(i for i,r in enumerate(order) if rows["Armor"][r][0].startswith(q))
            got = m.rows(q,0,len(order),False)
            if not damaged:
                require(got==expect,"Damaged spellings must preserve initials")
            if q=="XHL" or damaged:
                require(got,"Missing fallback or unaffected index")
        require(m.rows("\u9f99",0,len(order),False),"Lost literal Han path")
        require((m.convert("XIAN") is None)==damaged,"Unexpected composition fallback")
        counts["damaged_indices"] += 1


def survey(source,guests):
    rows,orders = reference(source)
    out = {}
    for pin,blob in guests:
        if pin["region"]!="jpn":
            continue
        m = Keyboard(pin,blob)
        book,spellings = tables(m,rows)
        counts = Counter()
        compose(m,book,counts)
        search(m,rows,orders,spellings,counts)
        failures(pin,blob,rows,orders,counts)
        out[pin["platform"]] = dict(counts)
    require(len(out)==2 and out["Azahar"]==out["Luma3DS"],"Missing or unequal coverage")
    return out


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(survey(args.catalog,profiles(args.linked)),sort_keys=True))
