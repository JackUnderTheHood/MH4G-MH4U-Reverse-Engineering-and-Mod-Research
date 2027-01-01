"""Steppe return-area audit. Isolated instruction windows, no live game.

The position table filters candidates. It cannot identify an active quest,
sleep pose, or a usable attachment surface. The seven excerpts start AFTER
the departure prerequisites. Their output feeds the same ratio predicate.
"""
from pathlib import Path
from struct import pack, unpack_from
import argparse
import json
import unicorn as uc
import unicorn.arm_const as arm

from native_profiles import BASE, INPUTS
from steppe_data import romfs, layout, check, u, sha

# First instruction, common call, USA/EUR starts, map register, owner register.
# The pinned JPN factory and slot +108 mapping is cross-checked separately.
FAMILIES = (
    ((1,2,3,4,5,6),0x6D5CEC,0x6D5D50,0x6EC4E0,0x6EC514,4,6),
    ((7,8),0x6E04E8,0x6E0520,0x6F6CDC,0x6F6D10,4,5),
    ((9,10),0x6EC8A0,0x6EC8F0,0x703094,0x7030C8,4,5),
    ((11,12,80,121),0x6FFDB8,0x6FFE28,0x7165AC,0x7165E0,4,5),
    ((25,94),0x772578,0x7725B4,0x788D68,0x788DA0,5,4),
    ((28,29,97),0x7A5D18,0x7A5D60,0x7BC504,0x7BC53C,4,5),
    ((88,122),0x89ECAC,0x89ED20,0x8B5448,0x8B5480,0,4),
)
GATES = (0x9277A4,0x93E074,0x93E0AC)
REG = [getattr(arm,"UC_ARM_REG_R"+str(i)) for i in range(13)]
OWNER, STATE, RESOURCE, STACK, RET = (0x02000000+i for i in (0,0x2000,0xB000,0xF000,0xF100))


def table(d, offset, target, stride=8):
    for i in range(64):
        if not offset or d[offset]==255:
            return 0
        if d[offset]==target:
            return offset
        offset+=stride
    raise ValueError("Missing EMD terminator")


def candidates(region):
    game = romfs.Game(romfs.DEFAULT,region.lower())
    check("data/em_data.arc" not in game.update.entries,"Unexpected override")
    arc = game.base.get("data/em_data.arc")
    check(sha(arc)=="1db9c6ec8ac38a1783059e2d429d0ccf09d93104af821066335f7290ec50d66e","Unexpected EMD archive")
    out = {}
    count = 0
    for (path,t),e in layout.archive_members(arc).items():
        if t!=0x0A0E48D4:
            continue
        count+=1
        d=layout.read_member(arc,e)
        check(d[:4]==b"emd\0" and u(d,4)==1,"EMD header")
        world=table(d,u(d,0x48),1)
        room=table(d,u(d,world+4),7,16) if world else 0
        if not room or not d[room+1]:
            continue
        key=int(path[-3:])
        q=u(d,room+4)
        n=d[room+1]
        check(q and q+n*12<=len(d),"Position table")
        out[key]=dict(positions=n,table=hex(q),threshold=d[u(d,0x58)+2])
    check(count==110 and set(out)=={k for row in FAMILIES for k in row[0]},"Unreviewed species set")
    return out


def names():
    # Use the user's English name table. This covers internal IDs too.
    game=romfs.Game(romfs.DEFAULT,"usa")
    d=game.update.get("eng/data/core_common.arc")
    b=next(layout.read_member(d,e) for (p,t),e in layout.archive_members(d).items()
           if p.split("\\")[-1]=="emName_eng" and t==0x62440501)
    check(b[:4]==b"lmd\0" and u(b,16)==123,"Enemy names")
    out={}
    for i in range(123):
        start,size,count=unpack_from("<III",b,u(b,28)+12*i)
        out[i]=b[start:start+size*2].decode("utf-16le")
    check(out[25]=="Seltas" and out[94]=="Desert Seltas","Name mapping")
    return out


def replay(index, region, named):
    buf=INPUTS[region][0].read_bytes()
    check(sha(buf)==INPUTS[region][1],"Wrong program")
    cand=candidates(region)
    c=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_ARM)
    def window(addr,end):
        left,right=addr&~4095,(end+4095)&~4095
        c.mem_map(left,right-left,uc.UC_PROT_ALL)
        c.mem_write(left,buf[left-BASE:right-BASE])
        c.mem_protect(left,right-left,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    def reg(i):
        return c.reg_read(REG[i])
    def run(a,b):
        c.emu_start(a,b,count=120)
        check(c.reg_read(arm.UC_ARM_REG_PC)==b,"Path did not reach "+hex(b))
    def word(addr,value):
        c.mem_write(addr,pack("<I",value))
    def target(addr):
        op=u(buf,addr-BASE)
        check(op>>24==0xEB,"Expected BL")
        return addr+8+4*(((op&0xffffff)^0x800000)-0x800000)
    gate=GATES[index]
    window(gate,gate+0x154)
    c.mem_map(OWNER,0x10000)
    c.reg_write(arm.UC_ARM_REG_C1_C0_2,0xF00000)
    c.reg_write(arm.UC_ARM_REG_FPEXC,0x40000000)
    word(OWNER+0xE28,STATE)
    word(RESOURCE+0x50,RESOURCE+0x100)
    check(u(buf,gate-BASE+0x150)==0x3C23D70A,"Ratio scale")
    rows=[]
    for ids,jpn,call,usa,eur,world,owner in FAMILIES:
        start=(jpn,usa,eur)[index]
        end=start+(call-jpn)
        check(target(end)==gate,"Unexpected common callee")
        window(start,end+4)
        for k in ids:
            result=dict(species=k,name=named[k],start=hex(start),call=hex(end),**cand[k])
            for ratio,room,expected in [(5,4,2),(80,4,0),(5,None,1)]:
                c.mem_write(STATE,bytes(0x8000))
                c.reg_write(REG[world],1)
                c.reg_write(REG[owner],OWNER)
                c.reg_write(arm.UC_ARM_REG_SP,STACK)
                c.mem_write(STATE+0x14B,bytes([1,room or result["target"]]))
                c.mem_write(STATE+0x1C0,bytes([k]))
                run(start,end)
                peer=reg(1)
                check(reg(0)==OWNER and peer in (5,7,9),"Owner or destination")
                result["target"]=peer
                word(STATE+0x3E8,ratio)
                word(STATE+0x3EC,100)
                word(STATE+0x1F0,0)
                c.mem_write(RESOURCE+0x102,bytes([result["threshold"]]))
                # Supply the getter result and use the default selector.
                # No external call or live manager is executed.
                c.reg_write(arm.UC_ARM_REG_LR,RET)
                run(gate,gate+0x34)
                c.reg_write(REG[0],RESOURCE)
                run(gate+0x38,gate+0x48)
                c.reg_write(REG[0],0)
                run(gate+0x54,RET)
                payload=bytes(c.mem_read(STATE+0x1F1,4))
                check(reg(0)==expected and payload==(bytes([1,0,1,peer]) if expected==2 else bytes(4)),
                      "Unexpected request "+str((region,k,peer,ratio,reg(0),payload)))
            rows.append(result)
    check([r["species"] for r in rows if r["target"]==7]==[25],"Area 07 destinations")
    return dict(image=sha(buf),predicate=hex(gate),trials=len(rows)*3,rows=rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    named=names()
    outputs={r:replay(i,r,named) for i,r in enumerate(INPUTS)}
    args.output.write_text(json.dumps(dict(
        scope="Isolated Steppe branch and ratio replays after eligibility. Getter and default selector supplied. No quest or rest pose executed.",
        profiles=outputs),indent=2)+"\n",encoding="utf8")
    print("Three profiles, 21 candidates, 189 conditional request trials. Only normal Seltas selected 07.")
