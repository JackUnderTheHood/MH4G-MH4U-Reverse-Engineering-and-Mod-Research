"""Drive the installed START callback in a suspended model of the SDK menu thread."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from linked_model import profiles
from native_index import require
from replay_native import ARENA, RETURN
from startup_model import VISIBLE, FRAMEWORK, Startup, catalog
from startup_policy import SETTINGS, LEGACY, STATUS, NORMAL, UNAVAILABLE, inventory, snapshot
from verify_ports import images

FULL = (1<<26)-1
FIXED = 1<<21
VALOR = 1<<30
HYBRID = 1<<31
PAIR = {4:1<<13,6:1<<7}
THREAD = ARENA+0x120000


def record(revision,known,on):
    payload = struct.pack("<4I",0x314c4f51,revision,known,on)
    h = 2166136261
    for byte in payload:
        h = ((h^byte)*16777619)&0xffffffff
    return payload+struct.pack("<I",h)


def selected(m):
    data = m.files[SETTINGS]
    require(len(data) in (20,40),"Switch journal size")
    for i in range(0,len(data),20):
        _,revision,known,on,_ = struct.unpack_from("<5I",data,i)
        require(data[i:i+20]==record(revision,known,on) and not on&~known,"Switch record")
        yield revision,known,on


class Session(Startup):
    """Park main at PluginMenu::Run, issue menu requests, then continue the same exit."""

    def hold(self,_):
        snapshot(self)
        self.cpu.emu_stop()

    def enter(self,bank,files=None):
        self.files = {k:bytearray(b) for k,b in (files if files is not None else {SETTINGS:b""}).items()}
        self.observer = self.hold
        require(self.before()==3,"Patch lifecycle")
        self.phase = "menu"
        a,c = self.a,self.cpu
        c.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for reg in self.regs:
            c.reg_write(reg,0)
        c.reg_write(a.UC_ARM_REG_SP,THREAD)
        c.reg_write(a.UC_ARM_REG_LR,RETURN)
        c.emu_start(self.main,RETURN,timeout=4500000,count=1000000)
        self.resume = c.reg_read(a.UC_ARM_REG_PC)
        require(self.menus==1 and self.word(self.life)==4 and self.resume==c.reg_read(a.UC_ARM_REG_LR)
                and self.text[0]<=self.resume<self.text[1],"Menu not suspended")
        self.frame = c.context_save()
        inventory(self,bank)
        self.at_open = list(self.tries)
        return self.poll() if self.state["start"] else None

    def leave(self,bank):
        a,c = self.a,self.cpu
        c.context_restore(self.frame)
        c.emu_start(self.resume,RETURN,timeout=1600000,count=250000)
        require(c.reg_read(a.UC_ARM_REG_PC)==RETURN and c.reg_read(a.UC_ARM_REG_SP)==THREAD and
                self.word(self.life)==5 and self.menus==1,"Unfinished menu exit")
        inventory(self,bank)

    def styles(self):
        full,slot,stock,spin,phial,hybrid,arts = self.valor()
        return full,hybrid,slot,stock,spin,phial,arts


def toggles(pin,blob,stock,bank):
    m = Session(pin,blob,stock)
    steady = (VISIBLE,VISIBLE,0,0)
    require(m.enter(bank)==steady and not m.files[SETTINGS],"Unexpected startup write")
    saves = 0
    # The 26 preference bits include two retired switches and a status-only row.
    for i in range(26):
        previous = bytes(m.files[SETTINGS])
        first = m.poll(i+1)
        bit = 1<<i
        if i in (7,13,21):
            require(first==steady and m.files[SETTINGS]==previous,"Retired or permanent switch")
            continue
        require(first==(VISIBLE,VISIBLE^bit,0,0),"Single switch off "+str(i))
        saves += 1
        require((saves,FULL,FULL^bit^PAIR.get(i,0)) in selected(m),"Mismatched saved bits")
        require(m.poll(i+1)==steady,"Single switch on "+str(i))
        saves += 1
        require((saves,FULL,FULL) in selected(m),"Missing saved choice")
    require(saves==46 and m.tries==m.at_open,"Unexpected hook install while switching")
    for choice,style in ((42,VALOR),(50,HYBRID),(42,VALOR),(42,0),(50,HYBRID),(50,0)):
        require(m.poll(choice+1)==steady and m.styles()[:2]==(int(style==VALOR),int(style==HYBRID)),
                "Exclusive blade styles")
        saves += 1
        require((saves,FULL|VALOR|HYBRID,FULL|style) in selected(m),"Style bits")
    journal = bytes(m.files[SETTINGS])
    states = list(m.styles())
    for i in (3,4,5,6,6,5,4,3):
        m.poll((48,55,49,52)[i-3]+1)
        states[i] ^= 1
        require(m.styles()==tuple(states) and m.files[SETTINGS]==journal,"Session-only option")
    require(m.tries==m.at_open,"Style switch changed hook allocation")
    m.leave(bank)
    return dict(persistent_switches=23,ignored_tickets=3,style_changes=6,
                session_changes=8,successful_saves=saves)


def arts(pin,blob,stock,bank):
    m = Session(pin,blob,stock)
    m.enter(bank)
    local = m.local
    valid = local["_ZN7ValorED12_GLOBAL__N_1L10ArtLoadoutEm"]
    choose = local["_ZN7ValorED12ChangeChoiceEm"]
    get = local["_ZN7ValorED7ArtSlotEm"]
    layout = local["_ZN7ValorED9ArtLayoutEv"]
    count = Counter()
    for i in range(4):
        for v in range(256):
            slots = [(v>>(2*j))&3 for j in range(4)]
            used = [t for t in slots if t]
            ok = i<3 and not (i and slots[3]) and len(set(used))==len(used)
            require(m.run(valid,(i<<30)|v)==int(ok),"Invalid art layout decision")
            count["valid" if ok else "invalid"] += 1
    def check(style,slots):
        require(m.run(layout)==style and tuple(m.run(get,i) for i in range(4))==slots and
                m.run(get,4)==0xffffffff,"Unexpected art slots")
    check(0,(1,2,0,0))
    m.run(choose,46 | 4<<8)
    check(0,(1,2,0,3))
    m.run(choose,51)
    check(1,(1,2,3,0))
    m.run(choose,46 | 3<<8)
    m.run(choose,43 | 5<<8)
    check(1,(1,2,3,0))
    m.run(choose,43 | 3<<8)
    check(1,(2,0,3,0))
    m.run(choose,51)
    check(2,(2,0,3,0))
    m.run(choose,44 | 2<<8)
    check(2,(2,1,3,0))
    for style,slots in ((0,(1,2,0,3)),(1,(2,0,3,0)),(2,(2,1,3,0))):
        m.run(choose,51)
        check(style,slots)
    require(not m.files[SETTINGS] and m.tries==m.at_open,"Loadout persisted to the switch journal")
    m.leave(bank)
    return dict(count)


def history(pin,blob,stock,bank):
    # Independent expectations, including an unsigned wrap and a half-range tie.
    on,off = record(8,FULL,FULL),record(9,FULL,0)
    damage = 1<<22
    p7 = (1<<19)-1
    old = 0xffffff
    tests = [
        ("forced-appearance",off,None,FIXED,0),
        ("torn-newer",on+off[:19],None,VISIBLE,0),
        ("corrupt-newer",on+off[:-1]+bytes([off[-1]^1]),None,VISIBLE,0),
        ("tied-revision",off+record(9,FULL,FULL),None,FIXED,0),
        ("wrap",record(0xffffffff,FULL,0)+record(0,FULL,FULL),None,VISIBLE,0),
        ("half-range",off+record(0x80000009,FULL,FULL),None,FIXED,0),
        ("outside-known",record(6,1,2),None,VISIBLE,0),
        ("old-target",record(4,old,old^(1<<23)),None,VISIBLE,0),
        ("paired-target",record(4,FULL,FULL^(1<<23)),None,VISIBLE^(1<<23),0),
        ("old-whetstone",record(4,FULL,FULL^(1<<13)),None,VISIBLE^(1<<4),0),
        ("old-tracking",record(4,FULL,FULL^(1<<7)),None,VISIBLE^(1<<6),0),
        ("old-damage",record(4,p7,p7^(1<<18)),None,VISIBLE^damage,0),
        ("legacy-off",b"",record(8,0xffff,0x7fff),VISIBLE^damage,0),
        ("legacy-blocked",record(4,damage,0),record(8,0xffff,0xffff),VISIBLE^damage,0),
        ("legacy-on",b"",record(8,0xffff,0xffff),VISIBLE,0),
        ("hybrid",record(7,FULL|VALOR|HYBRID,FULL|HYBRID),None,VISIBLE,HYBRID),
        ("valor",record(7,FULL|VALOR|HYBRID,FULL|VALOR),None,VISIBLE,VALOR),
        ("conflict",record(7,FULL|VALOR|HYBRID,FULL|VALOR|HYBRID),None,VISIBLE,0),
        ("partial-style",record(7,FULL|VALOR,FULL|VALOR),None,VISIBLE,0)
    ]
    for name,data,legacy,want,style in tests:
        files = {SETTINGS:data}
        if legacy is not None:
            files[LEGACY] = legacy
        m = Session(pin,blob,stock)
        mask = m.enter(bank,files)
        require(mask==(VISIBLE,want,0,0),"Restore "+name+" "+str(mask))
        require(m.styles()[:2]==(int(style==VALOR),int(style==HYBRID)) and m.files==files,
                "Style migration or read-only load "+name)
        m.leave(bank)
    m = Session(pin,blob,stock)
    m.enter(bank,{})
    require(m.poll(1)==(VISIBLE,VISIBLE^1,0,1),"Unavailable preference file")
    m.poll(43)
    require(m.styles()[:2]==(1,0) and m.word(m.start("styleSaveError")) and not m.files,
            "Unwritable style journal")
    m.leave(bank)
    return [t[0] for t in tests]+["unwritable"]


def failures(pin,blob,stock,bank):
    by_name = {v[0]:p for p,v in bank.items()}
    out = {}
    for name in ("SharedPlayerClockReplay","ValorArtPadReplay","ValorArtTouchReplay",
                 "GpWindowReplay","GqValidateHook","EditPollHook5","KeyPadHook6"):
        m = Session(pin,blob,stock)
        m.refuse = by_name[name]
        m.enter(bank)
        require(m.refuse not in m.active and any(s==m.refuse for s,*_ in m.tries),"Missing fault")
        if name.startswith(("SharedPlayerClock","Valor")):
            for i in (42,50,48,49,52,55):
                m.poll(i+1)
                require(m.valor()==UNAVAILABLE and not m.files[SETTINGS],"Unavailable options wrote settings")
        else:
            require(m.valor()==NORMAL,"Unrelated fault changed Valor")
        if name.startswith("Gq"):
            require(not m.state["guild"] and not any(bank[s][0].startswith("Gq") for s in m.active),
                    "Partial Guild Quest startup")
        out[name] = len(m.active)
        m.leave(bank)
    return out


def survey(images_by_region,guests):
    results = {}
    for pin,blob in guests:
        r = pin["region"]
        args = pin,blob,images_by_region[r],catalog(r)
        results[r+"-"+pin["platform"]] = {test.__name__:test(*args)
                                            for test in (toggles,arts,history,failures)}
    return results


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked)),sort_keys=True))
