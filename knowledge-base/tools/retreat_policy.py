"""Run the v1.2.8 small-monster policy on invented rosters in six linked profiles."""
from __future__ import annotations

import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import struct

from linked_model import Guest, profiles, HEAP, FRAME, h16, u32
from native_index import records, require, ROOT
from stock_flow import REGIONS

BINDINGS = {
    "ownerUpdateSite": (0x00936A14, 0x0094D32C, 0x0094D364),
    "ownerUpdate": (0x008F7D44, 0x0090E4E4, 0x0090E51C),
    "spawnTickSite": (0x00678B20, 0x0068F554, 0x0068F588),
    "spawnTick": (0x00673810, 0x0068A240, 0x0068A268),
    "localExitEndSite": (0x0085EB7C, 0x0087536C, 0x008753A4),
    "localExitEnd": (0x008FB2F8, 0x00911A98, 0x00911AD0),
    "hermitaurBuriedSite": (0x008E8310, 0x008FEAB0, 0x008FEAE8),
    "hermitaurBuriedRetire": (0x008E8448, 0x008FEBE8, 0x008FEC20),
    "markRetired": (0x008FE924, 0x009150C4, 0x009150FC),
    "selectScript": (0x00926C7C, 0x0093D54C, 0x0093D584),
    "selectAction": (0x0093755C, 0x0094DE74, 0x0094DEAC),
    "selectTarget": (0x009003F4, 0x00916B94, 0x00916BCC),
    "setTargetPosition": (0x009168C8, 0x0092D09C, 0x0092D0D4),
    "resolveAreaRequest": (0x0091F91C, 0x009361AC, 0x009361E4),
    "managerRoot": (0x00F12214, 0x00F32004, 0x00F32004),
    "hunterRoot": (0x0106C3F4, 0x0108BB8C, 0x0108BB8C),
    "spawnRecords": (0x0108F6E0, 0x010B04F0, 0x010B04F0),
    "hunter": (0x00E4F8F8, 0x00E6FEFC, 0x00E6FEFC),
    "scene1": (0x0066BE84, 0x006828B0, 0x006828D8),
    "scene2": (0x00675EF4, 0x0068C918, 0x0068C94C),
}
MAN = HEAP+0x1000
PLAYER = HEAP+0x4000
O = HEAP+0x10000
S = O+0xE30
BIG = O+0x10000
PEER = BIG+0x10000
TABLE = HEAP+0x60000
STREAM = TABLE+0x2000
PACK = {56:15,57:15,58:16,59:13,60:14}
SMALL = (*range(51,77),106,109,118)
WAIT = struct.pack("<f",4800.0)
OUT = ROOT/"regional/retreat-policy.json"


class Retreat(Guest):
    def __init__(self,pin,blob):
        super().__init__(pin,blob)
        self.map = {k:v[REGIONS.index(self.region)] for k,v in BINDINGS.items()}
        self.names = {}
        for field,n in (("enabled",1),("currentManager",4),("rooms",508),("retiredSpawns",512),
                        ("attempts",640),("outstandingScript",1),("lastSpawnRecord",4),("busy",1),
                        ("routes",232)):
            self.names[field] = self.find(lambda name:"10Q19Retreat" in name and
                    name.endswith("L"+str(len(field))+field+"E"),size=n)
        self.attempt = self.names["attempts"]
        self.record = self.map["spawnRecords"]
        self.routes = {r[0]:r[1:] for r in struct.iter_unpack("<6BH",self.get(self.names["routes"],232))}
        require(tuple(self.routes)==SMALL and sum(v[0]!=255 for v in self.routes.values())==13,
                "Unexpected selector inventory")
        self.vt = {int(k,16):int(r["table_"+self.region],16)
                   for r in records(ROOT/"regional/enemy-families.tsv") for k in r["selectors"].split(",")}
        for key in ("managerRoot","hunterRoot"):
            self.page(self.map[key])
        self.page(self.record,16384,writable=True)
        for key in ("markRetired","selectScript","selectAction","selectTarget",
                    "setTargetPosition","resolveAreaRequest"):
            self.delegate(self.map[key],self.answer(key))
        self.reset()

    def answer(self,key):
        def service(m,actor,x,y,z):
            require(actor==O,"Native request for unknown actor")
            if key=="selectScript":
                return int(m.accept)
            if key=="selectAction" and m.accept:
                m.put(S+0x1CA,bytes([x,y]))
            if key=="resolveAreaRequest":
                require(m.get(x,2)==b"\4\0","Unexpected local resolver mode")
                m.put(S+0x201,bytes([m.next_area,6]))
            if key=="markRetired":
                m.put(S+0x7984,b"\2")
            if key=="selectTarget":
                require((x,y,z)==(6,254,0),"Local target arguments")
                m.put(S+0x278,b"\6")
            if key=="setTargetPosition":
                require((x,y)==(S+0x198,0),"Position argument")
            return 0
        return service

    def actor(self,owner,slot,kind,hp=120,area=3):
        state = owner+0xE30
        self.put(owner,bytes(0x9200))
        self.put(owner,u32(self.vt[kind]))
        self.put(owner+0xE28,u32(state))
        self.put(MAN+0x18+4*slot,u32(owner))
        self.put(state+0x140,b"\1")
        self.put(state+0x1C0,bytes([kind,0,slot,0])+h16(123+slot))
        self.put(state+0x14C,bytes([area]))
        self.put(state+0x1D9,b"\1")
        self.put(state+0x3E8,u32(hp))
        return state

    def reset(self,kind=51,big=1):
        self.accept = True
        self.next_area = 2
        for name,n in (("rooms",508),("retiredSpawns",512),("attempts",640),
                       ("outstandingScript",1),("busy",1)):
            self.put(self.names[name],bytes(n))
        self.put(self.names["currentManager"],u32(MAN))
        self.put(self.names["lastSpawnRecord"],u32(128))
        self.put(self.names["enabled"],b"\1")
        self.put(self.map["managerRoot"],u32(MAN))
        self.put(self.map["hunterRoot"],u32(PLAYER))
        self.put(PLAYER,u32(self.map["hunter"]))
        self.put(PLAYER+0xE30,u32(PLAYER+0x1000))
        self.put(PLAYER+0x1009,b"\3")
        self.put(MAN,bytes(0x100))
        self.actor(O,0,kind)
        if big:
            self.actor(BIG,1,big)
        self.put(S+0xB04,u32(TABLE))
        self.put(TABLE,bytes(0x2100))
        if kind in self.routes:
            group,entry,op,*_ = self.routes[kind]
            if group!=255:
                self.put(TABLE+4*group,u32(TABLE+0x100))
                self.put(TABLE+0x100+4*entry,u32(STREAM))
                self.put(STREAM,bytes([op]))
        self.put(self.record,bytes(0x80))
        self.put(self.record,bytes([1,0,kind]))
        self.put(self.record+8,b"\4\0\3")
        self.put(self.record+0x18,h16(123))
        self.put(self.record+0x1C,WAIT)

    def tick(self,record=None):
        pc = self.policy("Q19SpawnTickPolicy",{0:MAN,1:record if record is not None else self.record})
        require(pc in (self.map["spawnTick"],self.map["spawnTickSite"]+4) and
                self.word(FRAME+60)==self.map["spawnTickSite"]+4,"Spawn continuation")
        return pc!=self.map["spawnTick"]

    def owner(self,actor=O):
        pc = self.policy("Q19OwnerPolicy",{0:actor})
        require(pc==self.map["ownerUpdate"] and self.word(FRAME+60)==self.map["ownerUpdateSite"]+4,
                "Ordinary owner update")
        return self.word(self.attempt+12,1)

    def endpoints(self):
        return [next(key for key,value in self.map.items() if value==e[0]) for e in self.events]


def rosters(m):
    for kind in range(124):
        m.reset(kind=51,big=kind)
        expect = (1<=kind<=49 or 77<=kind<=80 or kind in (82,105,107,108,110)
                  or 88<=kind<=103 or 112<=kind<=117 or 119<=kind<=122)
        require(m.tick()==expect,"Large selector "+str(kind))
        m.reset(kind)
        require(m.tick()==(kind in SMALL),"Small selector "+str(kind))
    for kind,leader in PACK.items():
        m.reset(kind,leader)
        require(not m.tick(),"Pack exemption")
        m.actor(PEER,2,leader)
        require(not m.tick(),"Repeated leader")
        m.actor(PEER,2,1)
        require(m.tick(),"Mixed large actors")
    for hp,active,area,hunter,stage in itertools.product((0,57),(0,1),(2,3),(2,3),(0,1,2)):
        m.reset()
        large = m.actor(BIG,1,1,hp,area)
        m.put(large+0x140,bytes([active]))
        m.put(large+0x143,bytes([stage]))
        m.put(PLAYER+0x1009,bytes([hunter]))
        require(m.tick()==bool(active and hp and stage<2 and area==hunter==3),"Room pressure")
    for field,address in (("enabled",m.names["enabled"]),("manager",m.map["managerRoot"]),
                          ("actor",BIG),("hunter",PLAYER),("active",m.record)):
        m.reset()
        m.put(address,b"\0" if field in ("active","enabled") else u32(0))
        require(not m.tick(),"Unqualified spawn hold")
    for name in ("scene1","scene2","other"):
        m.reset()
        caller = m.map.get(name,100)
        end = m.policy("Q19SpawnEntryPolicy",{0:MAN,1:m.record},lr=caller)
        if name=="other":
            require(end==m.find("Q19SpawnNativePrologue") and m.word(FRAME+8)==MAN,"Unknown entry")
        else:
            require(end==caller and not m.word(FRAME+8),"Scene admission")
    m.reset()
    require(not m.tick(m.record+1) and not m.tick(m.record+128*128),"Unbounded record")
    m.put(m.record+127*128,m.get(m.record,128))
    require(m.tick(m.record+127*128),"Last record")


def entrances(m):
    for kind in SMALL:
        m.reset(kind)
        m.owner(BIG)
        program,entry,opcode,group,act,movement = m.routes[kind]
        step = m.owner()
        calls = m.endpoints()
        if program==255:
            require(step==2 and calls==["selectAction"] and m.events[-1][1:]==(O,group,act,0) and
                    m.get(S+0x1CA,2)==bytes([group,act]),"Direct terminal")
        else:
            require(step==1 and calls==(["resolveAreaRequest"] if kind==62 else [])+["selectScript"]
                    and m.events[-1][1:]==(O,program,entry,0) and m.get(S+0x1F1,4)==b"\1\0\0\xff"
                    and not m.word(S+0x201,2),"Script request or scratch")
            m.reset(kind)
            m.put(STREAM,b"\xFF")
            require(m.tick() and m.owner()==(3 if kind==62 else 2) and m.endpoints()==["selectAction"],
                    "Wrong first command")
        m.reset(kind)
        m.put(S+0x1CA,b"\x0a")
        require(m.tick() and m.owner()==0 and not m.events,"Hard hit bypass")
        m.put(S+0x1CA,b"\0")
        require(m.owner() in (1,2),"Retry after hard hit")
    for kind in range(73,77):
        m.reset(kind)
        m.put(S+56,u32(PEER))
        require(m.tick() and m.owner()==0 and not m.events,"Linked actor")
    m.reset(62)
    m.next_area = 3
    require(m.tick() and m.owner()==3 and m.endpoints()==["resolveAreaRequest","selectAction"],
            "Local exit selection")
    for phase in (1,2):
        m.put(S+0x144,bytes([phase]))
        value = m.policy("Q19LocalExitEndPolicy",{0:O})
        require(value==m.map["markRetired" if phase==2 else "localExitEnd"],"Local exit boundary")
    m.reset(109)
    require(m.tick() and m.owner()==2,"Burrow entrance")
    m.put(S+0x1CA,b"\7\x11")
    require(m.owner()==2 and not m.events,"Replayed the first burrow action")
    for hp in (0,88):
        m.put(S+0x3E8,u32(hp))
        value = m.policy("Q19HermitaurBuriedPolicy",{0:S,5:O})
        require(value==(m.map["hermitaurBuriedRetire"] if hp else m.map["hermitaurBuriedSite"]+4)
                and m.word(FRAME+12)==0x79AF,"Buried continuation")


def interruptions(m):
    # Stale local requests, interrupted travel and a target that is still in use.
    for kind in (52,56,57,58,59,60,62,64,106,118):
        for goal,guard in itertools.product((5,254),("clear","other","target","portal","motion","running")):
            m.reset(kind)
            require(m.tick() and m.owner()==1,"Start interruption")
            m.put(S+0x1F2,b"\1")
            m.put(S+0x201,bytes([goal,goal]))
            m.put(S+0x1CA,b"\x0a\3")
            require(m.owner()==1 and m.word(m.attempt+13,1)==goal,"Remember interrupted room")
            m.put(S+0x1CA,b"\1\1")
            if guard=="other":
                m.put(S+0x1F3,b"\6")
            elif guard=="target":
                m.put(S+0x278,b"\10")
            elif guard=="portal":
                m.put(S+0x1EE,b"\1\1\1")
            elif guard=="motion":
                m.put(S+0x144,b"\1")
            elif guard=="running":
                m.put(S+0xB0C,bytes(m.routes[kind][:2]))
                m.put(S+0xB08,u32(STREAM))
            status = m.owner()
            if guard=="clear":
                require(status==(1 if goal==254 else 6) and m.endpoints()[-1:]==["selectScript"] and
                        m.get(S+0x1F1,4)==b"\1\0\0\xff","Recover stale route")
            else:
                require(status==1 and not m.events and m.get(S+0x1F1,2)==b"\1\1","Protected departure")
            require(m.word(m.attempt+18,1)==0,"Interrupted attempt counted as a rejection")

    for kind,hit in ((56,0x0003),(57,0x0303),(64,0x0003)):
        for target in (0,8):
            m.reset(kind)
            require(m.tick() and m.owner()==1,"Terrain script")
            for cycle in range(2):
                m.put(S+0x1F2,b"\1")
                m.put(S+0x201,b"\xFE\xFE")
                m.put(S+0x1CA,h16(hit))
                require(m.owner()==1 and m.word(m.attempt+17,1)==1,"Terrain interruption")
                m.put(S+0x1CA,b"\1\1")
                m.put(S+0x278,bytes([target]))
                m.put(S+0xB50,bytes(m.routes[kind][:2]))
                m.put(S+0xB0C,b"\7\0")
                value = m.owner()
                require(value==(1 if cycle==0 else 2) and m.word(m.attempt+16,1)==cycle+1,
                        "Terrain restart budget")
                actions = m.endpoints()
                require(("selectScript" if cycle==0 else "selectAction") in actions and
                        ("setTargetPosition" in actions)==(kind==64 and cycle==1) and
                        "markRetired" not in actions,"Terrain terminal or position")

    for blocked in ("none","portal","command","moving","inactive","lost","request"):
        m.reset()
        m.accept = False
        require(m.tick() and m.owner()==4 and m.word(m.attempt+18,1)==1,"Rejection count")
        require(m.owner()==4 and not m.events,"Same action retried")
        m.put(S+0x1CA,b"\1\1")
        offset = {"portal":0x1EE,"command":0x1CF,"moving":0x144,"inactive":0x143,
                  "lost":0x278,"request":0x1F1}.get(blocked)
        if offset:
            m.put(S+offset,bytes([9 if blocked=="lost" else 2 if blocked=="inactive" else 1]))
        m.owner()
        require(("markRetired" in m.endpoints())==(blocked=="none") and
                m.word(S+0x7984,1)==(2 if blocked=="none" else 0),"Terminal fallback gate")


def terrain_pairs(m):
    # Cover every listed interruption, adjacent IDs and the other script users.
    matrix = {
        56:(0x0003,0x0103,0x0203,0x0901,0x0A01),
        57:(0x0303,0x0403,0x0503,0x0C01,0x0D01),
        **{k:(0x1403,0x1503,0x1603,0x1507,0x0201) for k in (58,59,60)},
        62:(0x0003,0x0203,0x0603),
        64:(0x0003,0x0103,0x0203,0x0201),
        106:(0x0003,0x0103,0x0203),
    }
    controls = Counter()
    for kind,(program,*_) in m.routes.items():
        if program==255:
            continue
        actions = matrix.get(kind,())
        tests = {(v+delta)&65535 for v in actions for delta in (-256,0,256)} or {3}
        for pair,goal in itertools.product(sorted(tests),(5,254)):
            m.reset(kind)
            require(m.tick() and m.owner()==1,"Open terrain control")
            m.put(S+0x1F2,b"\1")
            m.put(S+0x201,bytes([goal,goal]))
            m.put(S+0x1CA,h16(pair))
            local = goal==254 and kind in (56,57,64)
            chosen = pair in actions
            require(m.owner()==1 and m.word(m.attempt+13,1)==(goal if chosen else 255) and
                    m.word(m.attempt+17,1)==(local and chosen),"Classify terrain interruption")
            controls[chosen] += 1
            m.put(S+0x1CA,b"\1\1")
            m.put(S+0xB0C,b"\7\0")
            require(m.owner()==(6 if chosen and goal==5 else 1) and
                    m.word(m.attempt+16,1)==int(local and chosen) and
                    ("selectScript" in m.endpoints())==chosen and not m.word(m.attempt+18,1),
                    "Reissue after terrain interruption")
    require(controls[True]==70 and controls[False]>=60,"Terrain coverage")


def retirement(m):
    def note():
        pc = m.policy("Q19RetireRecordPolicy",{0:m.record,5:O,7:m.map["managerRoot"]})
        require(pc==m.find("Q19RetireRecordNative"),"Record resume")
        return m.get(m.names["retiredSpawns"],4)
    for hp,mode,mark,area,published in itertools.product((0,20),(0,3),(0,2),(3,5,254),(0,1)):
        m.reset()
        require(m.tick() and m.owner()==2,"Retirement setup")
        m.put(S+0x14C,bytes([area]))
        m.put(S+0x3E8,u32(hp))
        m.put(S+0x7984,bytes([mark]))
        m.put(S+0x798A,bytes([mode]))
        m.put(m.record+0x4C,bytes([published]))
        success = bool(hp and mode==0 and mark==2 and area!=5 and not published)
        require(note()==(h16(123)+bytes([51,3]) if success else bytes(4)),"Retirement identity")
        m.put(BIG+0xE30+0x3E8,u32(0))
        require(not m.tick() and m.get(m.record+0x1C,4)==(bytes(4) if success else WAIT),"Retirement wait")
    for reason in ("left","dead","state","published","key","room","species","still","extra"):
        m.reset()
        require(m.tick() and m.owner()==2,"Release setup")
        m.put(S+0x7984,b"\2")
        require(note()!=bytes(4),"Missing retirement")
        m.actor(BIG,1,1,120 if reason!="dead" else 0,3 if reason in ("still","dead") else 4)
        if reason=="extra":
            m.actor(PEER,2,2)
        if reason in ("state","published","key","room","species"):
            off = {"state":8,"published":76,"key":24,"room":10,"species":2}[reason]
            m.put(m.record+off,bytes([52 if reason=="species" else 1]))
        hold = m.tick()
        keep = reason in ("still","extra")
        require(hold==keep and (m.word(m.record+0x1C)==0)==(reason in ("left","dead")) and
                bool(m.word(m.names["retiredSpawns"]))==keep,"Record revalidation")
    for slot,prior in itertools.product((0,1,32),(0,1)):
        m.reset(56)
        require(m.tick() and m.owner()==1 and m.word(m.names["outstandingScript"],1),"Pending exit")
        m.put(m.names["retiredSpawns"],h16(123)+bytes([56,3]))
        m.put(MAN+24,u32(O if prior else 0))
        out = m.policy("Q19SpawnPublishPolicy",{4:O,5:slot,6:MAN,7:MAN+24})
        clear = slot==0 and not prior
        require(out==m.find("Q19SpawnPublishNative") and bool(m.word(m.attempt))!=clear and
                bool(m.word(m.names["retiredSpawns"]))!=clear and
                bool(m.word(m.names["outstandingScript"],1))!=clear,"Reused identity cleanup")
    m.reset()
    require(m.tick() and m.owner()==2,"Reset setup")
    require(m.policy("Q19ResetPolicy",{0:MAN})==m.find("Q19ResetNativePrologue") and
            not m.word(m.names["currentManager"]) and m.get(m.attempt,640)==bytes(640),"Roster reset")


def run(entries):
    checks = []
    config = None
    seen = []
    for pin,blob in entries:
        m = Retreat(pin,blob)
        row = dict(region=m.region,platform=m.build)
        for test in (rosters,entrances,interruptions,terrain_pairs,retirement):
            start = m.calls
            test(m)
            row[test.__name__] = m.calls-start
        row["calls"] = m.calls
        checks.append(row)
        seen.append(pin)
        if config is None:
            config = m.routes
        require(config==m.routes,"Per-build route drift")
    require(seen==list(records(ROOT/"regional/packages-128.tsv")) and len(seen)==6,"Profile coverage")
    return dict(scripted=13,direct=16,profiles=checks,launches=sum(r["calls"] for r in checks)),config


def connect(routes,titles,programs):
    import enemy_scripts as emc
    starts = emc.probes.lookup(programs)
    proofs = {}
    for reg in REGIONS:
        files,requests,_ = emc.effective(titles,programs[reg],reg,starts[reg])
        rows = []
        for kind,(program,entry,opcode,group,act,motion) in routes.items():
            key = requests[kind][1]
            data = files[kind,key]
            spans = emc.directory(data)
            if program!=255:
                selected = [r for r in spans if (r.group,r.index)==(program,entry)]
                require(len(selected)==1 and data[selected[0].offset]==opcode,
                        f"Script gate {reg} {kind}")
            rows.append((kind,key,PACK.get(kind,""),program if program!=255 else "",
                         entry if program!=255 else "",opcode if program!=255 else "",
                         group,act,"" if motion==65535 else motion))
        proofs[reg] = rows
    require(len({tuple(r) for r in proofs.values()})==1,"Regional script gate disagreement")
    return emc.render("selector command leader program entry initial_opcode group action movement_pair".split(),
                      proofs["jpn"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("linked",type=Path,help="Private tree containing the four exact linked images")
    p.add_argument("--titles",type=Path)
    p.add_argument("--config",type=Path)
    args = p.parse_args()
    require(bool(args.titles)==bool(args.config),"Supply both stock inputs or neither")
    report,routes = run(profiles(args.linked))
    require(report==json.loads(OUT.read_text(encoding="utf-8")),"Retreat profile drift")
    if args.titles:
        from verify_ports import images
        checked = connect(routes,args.titles,images(args.config))
        require(checked==(ROOT/"formats/retreat-routes.tsv").read_bytes(),"Retreat route drift")
    print(json.dumps(dict(report,verified_scripts=bool(args.titles)),sort_keys=True))


if __name__=="__main__":
    main()
