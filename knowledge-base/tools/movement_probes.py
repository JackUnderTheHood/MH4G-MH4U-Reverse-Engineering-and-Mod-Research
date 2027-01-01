"""Guard stamina, local movement and the player floor query, including cache and ownership controls."""

from itertools import product
import math
import struct

from actor_probes import load_word
from binding_probes import tail
from control_probes import Controls, PLAYER, WORK, DATA, ZONE, TEST, CAM, MASK, real
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32, h16
from stock_flow import REGIONS

WORLD = ARENA+0x50000
MAP = ARENA+0x70000
CHECK = (299,3692,4498,10202,10203,18619,19249,19262,19265,19281,19461,19520,19522,
         19558,19624,19668,19695,19706,19727,19765,19775,19880,24337,24349)


def lookup(images):
    spans = {4498:0x50,10202:0x30,10203:0x30,18619:0x4c,19249:0x44,19262:0x24,
             19265:0x14,19281:0x18,19365:0x50,19461:0x28,19520:0x84,19522:0xf4,19558:0x34,
             19526:0x124,19624:0x34,19668:0x64,19673:0xb8,19695:0x1c8,19706:0x50,19727:0x50,
             19765:0x110,19775:0xdc,19880:0x68,24337:0x88,24349:0x78}
    result = recover(images,{i:(0,n) for i,n in spans.items()})
    for g,r in result.items():
        im = images[g]
        targets(im,r,((19695,0x128,3692),))
        targets(im,r,((3692,0x34,19775),(3692,0x40,19727),(3692,0x68,3706),(19695,0x78,18619),
                      (19668,0x44,19695),(18619,0x1c,10203),(18619,0x28,10202),
                      (19520,0x2c,18619),(19522,0x3c,10203),(19522,0x48,10202),(19522,0x70,18619),
                      (19522,0x84,10203),(19522,0x90,10202),(19249,0x14,19208),(19558,0x14,24319),
                      (19461,0x14,19414),(19706,0x10,24314),(19706,0x20,19265),(19624,8,19673),
                      (19775,0x28,24349),(19775,0x68,24337),(19526,0x28,13972),(19765,0xa0,24315),
                      (19765,0xbc,24315),(19727,0x3c,24319),(19765,0x14,24319),(19526,0x14,24319)))
        for i,offsets in ((19673,(0x1c,0x44,0x70)),(19765,(0x2c,0x44,0x58,0x74,0x8c)),
                          (19526,(0xa8,0x110))):
            targets(im,r,[(i,off,24318) for off in offsets])
        r[299] = tail(im,r[19880]+0x68)
        r["stick"] = tail(im,r[19706]+0x50)
        r["request"] = tail(im,r[19558]+0x34)
        targets(im,r,(("request",0x18,19262),("request",0x48,21316)))
        for i,p,dest in ((19624,0x34,19765),(19765,0x110,19526),(19249,0x44,19208),
                         (19281,0x18,19249),(299,0x28,4498)):
            require(tail(im,r[i]+p)==r[dest],"Movement delegate changed")
        r["camera"] = load_word(im,r[19558]+0x3c)
        r["zone"] = load_word(im,r[24319]+0x60)
        require(r["zone"]==load_word(im,r[19262]+0x24)==load_word(im,r[24315]+0x88)
                and r["camera"]==load_word(im,r[19365]+0x58)
                and load_word(im,r[10202]+0x34)==load_word(im,r[10203]+0x34),"Movement roots")
        r["quest"] = load_word(im,r[19526]+0x124)
        r["map"] = load_word(im,r[19727]+0x50)
        r["floor"] = load_word(im,r[19695]+0x1c8)
        r["gate"] = 0xad4c if g=="jpn" else 0xad50
    return result

def vget(m,index=0):
    return struct.unpack("<f",u32(m.uc.reg_read(m.a.UC_ARM_REG_S0+index)))[0]


def vector(*vals):
    return struct.pack("<"+"f"*len(vals),*vals)


def close(m,p,*vals,tol=0.0001):
    got = struct.unpack("<"+"f"*len(vals),m.get(p,4*len(vals)))
    require(all(abs(x-y)<=tol for x,y in zip(got,vals)),f"Expected {vals}, got {got}")


def stamina(m):
    m.bind(m.r["quest"],WORLD)
    m.put(DATA+0x10,vector(19,98,4))
    m.put(PLAYER+0x14,real(3))
    m.put(WORK,bytes(0xa00))
    m.put(ZONE,bytes(0x80))
    m.put(DATA+0x30,bytes(4))
    gate = m.r["gate"]
    other = 0xad4c+0xad50-gate

    def trial(index,key,cost,*,conditional=0,aux=0,block="",modifier=0,left=900):
        m.put(DATA+0x354,vector(left,900))
        m.put(DATA+0x2fc,h16(key)+h16(modifier)+bytes(36))
        m.put(DATA+0x2f8,u32(aux))
        m.put(WORK+0x1f4,u32(0x10000000 if modifier else 0))
        m.put(WORK+0x220,real(block=="first"))
        m.put(WORK+0x838,real(block=="second"))
        m.put(DATA+0x33,[int(block=="foreign")])
        m.put(WORLD+gate,u32(100 if block=="gate" else 0))
        m.put(WORLD+other,u32(0 if block=="gate" else 100))
        m.set_vector(-200,0)
        m.call(index,PLAYER,conditional,writes=() if block else {(DATA+0x354,4)})
        require((m.r[19526] in m.trace)==(block!="foreign") and
                m.get(DATA+0x10,12)==vector(19,98,4),"Stamina delegate or coordinate change")
        reduction = 0.5 if modifier==37 else 0.25 if modifier==36 else 1
        goal = left if block else max(0,left-cost*reduction)
        close(m,DATA+0x354,goal,900)
    for raw in range(256):
        m.put(WORK+0x4bf,[raw])
        for flag in (0,0x2000):
            m.put(WORK+0xf0,u32(flag))
            score = max(1,raw-10) if flag else raw
            trial(19624,0,150 if score<15 else 200 if score<40 else 360)
            require(m.r[19673] in m.trace and m.r[19765] in m.trace,"Impact consumers")
    m.put(WORK+0xf0,u32(0))
    for raw,key in product((14,15,24,25,34,35,39,40,49,50,59,60),(0x62,0x63,0x64)):
        m.put(WORK+0x4bf,[raw])
        score = max(1,raw-20) if key==0x62 else max(1,raw-10) if key==0x63 else raw+10
        trial(19624,key,150 if score<15 else 200 if score<40 else 360)
    for blockage,modifier,left in product(("","first","second","gate","foreign"),(0,36,37),(100,900)):
        m.put(WORK+0x4bf,[40])
        trial(19624,0,360,modifier=modifier,block=blockage,left=left)
    for key,rank in ((0,0),(201,2),(202,1),(7,1),(203,-1),(204,-2)):
        for aux,conditional,block in product((0,4,33,0x2104),(0,1),("","foreign")):
            adjusted = rank+int(aux in (4,0x2104))+int(conditional and aux in (33,0x2104))
            cost = (270,240,200,150,100)[min(4,adjusted+2)]
            trial(19765,key,cost,conditional=conditional,aux=aux,block=block)


def command(m):
    for p in range(4):
        for length in range(68):
            m.put(TEST,bytes([0x6d])*80)
            writes = {(TEST+p+j,k) for j in range(length) for k in (1,2,4) if j+k<=length}
            m.call(299,TEST+p,length,writes=writes)
            require(m.get(TEST,80)==bytes([0x6d])*p+bytes(length)+bytes([0x6d])*(80-p-length),
                    "Clear outside request")
            if p==0:
                m.call(4498,TEST,length,0xa5a5a5a5,writes=writes)
                require(m.get(TEST,80)==bytes([0xa5])*length+bytes([0x6d])*(80-length),"Aligned fill")
    for ptr,ticks in product((0,TEST,TEST+4),(-100,0,1,15,0x7fffffff,-0x80000000)):
        base = WORK+0x100
        want = bytearray([0x7b])*0x50
        m.put(base,want)
        want[:4] = u32(ptr)
        want[4:0x3a] = bytes(0x36)
        want[0x40:0x49] = real(ticks)+bytes(5)
        writes = {(base+j,k) for j in range(0x3a) for k in (1,2,4) if j+k<=0x3a}
        m.call(19880,PLAYER,ptr,ticks&MASK,writes=writes|{(base+64,4),(base+68,4),(base+72,1)})
        require(m.get(base,0x50)==want and m.r[299] in m.trace and m.r[4498] in m.trace,
                "Command initialization or padding")


def trig(m):
    for angle in range(0,65536,32):
        radians = math.tau*angle/65536
        for i,ref in ((10202,math.cos),(10203,math.sin)):
            m.call(i,angle)
            require(abs(vget(m)-ref(radians))<=0.00008,"Lookup interpolation")
    for angle,x,z in product(range(0,65536,512),(-3,0,4),(-1,5)):
        theta = math.tau*angle/65536
        m.put(TEST,vector(x,7,z,19))
        m.call(18619,TEST,angle|0x10000,writes={(TEST,4),(TEST+8,4)})
        close(m,TEST,x*math.cos(theta)+z*math.sin(theta),7,z*math.cos(theta)-x*math.sin(theta),19)
    for p,y,r,speed,dt in product((0,1,2,3),(0,1,2,3),(0,1,2,3),(-1,0,4),(0.5,2)):
        m.put(DATA+0x20,struct.pack("<III",p<<14,y<<14,r<<14))
        m.put(PLAYER+0x14,real(dt))
        for i in (19520,19522):
            m.set_vector(speed,0)
            m.put(DATA+0x10,vector(5,10,4))
            m.call(i,PLAYER,writes={(DATA+0x10+j,4) for j in (0,4,8)})
            sn,cs = (0,1,0,-1),(1,0,-1,0)
            dx = cs[y] if i==19520 else cs[r]*sn[y]*cs[p]+sn[r]*sn[p]
            dz = -sn[y] if i==19520 else cs[y]*cs[p]
            close(m,DATA+0x10,5+dt*speed*dx,10,4+dt*speed*dz)

def input_policy(m):
    m.put(WORK,bytes(0xa00))
    m.put(DATA,bytes(0x800))
    m.put(ZONE,bytes(0xd00))
    for byte in range(256):
        m.put(DATA+0x6f9,[byte])
        require(m.call(19265,PLAYER)==int(byte==1),"State gate")
    for kind,body,actor,slot,length in product((3,4,5,6,10,15,16),(0,1,2),(0,1,2),(0,1),
                                               (0,49,50,89,90,109,110,65535)):
        m.put(DATA+0x31,[kind])
        m.put(DATA+0x6f9,[body])
        m.put(WORK+0x50d,[actor])
        m.put(DATA+0x3c4,h16(50)*2)
        m.put(DATA+0x3c4+2*slot,h16(length))
        blocked = kind in (4,5,6,15) and body==actor==1
        value = 3 if length>=110 else int(length>=50)
        require(m.call(19706,PLAYER,slot)==(0 if blocked else value)
                and (m.r["stick"] in m.trace)!=blocked,"Stick class or exclusion")
    for area,room in product((0,1,127,255),(0,1,127,255,256,MASK)):
        m.put(DATA+9,[area])
        m.put(ZONE+0xc90,u32(room))
        require(m.call(19262,PLAYER)==int(area==room),"Room equality")
        for local,force in product((0,1),(0,1,2)):
            m.put(DATA+0x33,[1-local])
            m.call(19558,PLAYER,17,force,stubs={m.r[21316]:lambda *_:0})
            expect = bool(local or force) and area==room
            require(m.events==([(m.r[21316],CAM,CAM+0x1670,DATA+0x10,17)] if expect else []),
                    "Camera action gate")


def actions(m):
    for speed,flags,layers in product((-3,0,0.75),(0,2,5,255),(0,1,2)):
        m.put(PLAYER+0x234,u32(layers))
        for idx in (19249,19281):
            samples = []
            def check(client,*args):
                samples.append((args,*(vget(client,j) for j in range(3))))
            m.set_vector(speed,4)
            m.uc.reg_write(m.a.UC_ARM_REG_S2,0)
            m.call(idx,PLAYER,19,flags,stubs={m.r[19208]:check})
            reverse = idx==19281 and speed<0
            expected = [((PLAYER,0,19,flags|(2 if reverse else 0)),abs(speed) if reverse else speed,4,int(idx==19281))]
            if layers>1:
                expected.append(((PLAYER,1,65535,0),0,0,1))
            require(samples==expected,"Motion request")
    for prior,byte,code in product((0,1,255),(0,9,255),(0,12,33)):
        m.put(DATA+0x376,[prior])
        m.put(DATA+0x6fa,[byte])
        def action(client,*args):
            require(client.get(DATA+0x376,1)==bytes([1]) and client.get(DATA+0x6fa,1)==bytes([byte]),
                    "Action byte order")
        m.call(19461,PLAYER,2,0,code,stubs={m.r[19414]:action},writes={(DATA+0x376,1),(DATA+0x6fa,1)})
        require(m.events==[(m.r[19414],PLAYER,2,0,code)] and not m.get(DATA+0x6fa,1)[0],"Action wrapper")


def special(cls,code):
    return cls==0 and code in (120,121) or cls==6 and code in (9,35,74,75,76,79,83,84,85)


def masks(m):
    m.bind(m.r["map"],MAP)
    m.put(DATA,bytes(0x800))
    m.put(WORK,bytes(0xa00))
    m.put(ZONE,bytes(0xd00))
    for area,bits,action,local in product((0,1,2,30,31,32,40,255),(0,1,2,1<<31,MASK),(0,2,3),(0,1)):
        m.put(MAP+0x18,u32(bits))
        m.put(DATA+9,[area])
        m.put(DATA+0x370,[action])
        m.put(DATA+0x33,[1-local])
        expected = 4*int(bool(bits>>area&1))|int(action==2)<<17|local<<18
        require(m.call(19727,PLAYER)==expected,"Local floor mask")
    for cls,code in product((0,1,5,6,7),range(160)):
        m.put(DATA+0x371,[cls])
        m.put(DATA+0x372,h16(code))
        require(m.call(24337,PLAYER)==special(cls,code),"Special collision combination")
    for flags,second,cls,code,x,y in product((0,0x4000,0x20000000),(0,0x4000),(0,1),(139,140,141),
                                             (0,1),(0,1)):
        m.put(WORK+0xf0,u32(flags))
        m.put(WORK+0xf8,u32(second))
        m.put(DATA+0x371,[cls])
        m.put(DATA+0x372,h16(code))
        selected = bool(flags&0x4000 or x and flags and second or y and cls==0 and code==140)
        require(m.call(24349,PLAYER,x,y)==selected,"Alternate collision gate")
    for cls,code,move,flags,mode,extra in product((0,6,7),(0,9,13,15,16,120,121),(0,2),
                                                 (0,0x4000,0x20000,0x24000),(0,17),(0,8)):
        m.put(DATA+0x370,[move,cls])
        m.put(DATA+0x372,h16(code))
        m.put(DATA+0x478,u32(extra))
        m.put(WORK+0xf0,u32(flags))
        m.put(WORK+0x5a8,u32(mode))
        want = 2 | int(bool(extra))<<11 | int(bool(flags&0x4000))<<16 | int(move==2)<<22
        if mode or flags&0x20000 or cls==7 and code in (13,15,16):
            want |= 128
        if special(cls,code) and cls:
            want |= 0x2000
        require(m.call(19775,PLAYER)==want,"Actor floor mask")

def floor(m):
    m.bind(m.r["floor"],TEST)
    m.bind(m.r["map"],MAP)
    m.put(DATA,bytes(0x800))
    m.put(WORK,bytes(0xa00))
    m.put(ZONE,bytes(0xd00))
    m.put(DATA+9,[2])
    m.put(MAP+0x18,u32(4))
    m.put(DATA+0x10,vector(12,200,3))
    m.put(DATA+0x6e8,vector(31,201,-10))
    for a,b in product((0,2,4,256),(0,2,0x1000)):
        def mask(cpu,owner,left,right,area):
            sp = cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP)
            require((owner,left,right,area)==(TEST,DATA,WORK,2) and
                    cpu.get(sp,16)==u32(output)+u32(a|0x40004)+u32(b|2)+u32(0),"Composed floor masks")
            cpu.set_vector(141,0)
        output = TEST+0x18
        m.call(3692,TEST,PLAYER,DATA,WORK,stack=(2,output,a,b,0),stubs={m.r[3706]:mask})
        require(len(m.events)==1 and vget(m)==141,"Floor delegation")

    def height(cpu,owner,first,second,area):
        sp = cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP)
        flag = cpu.word(sp)
        require((owner,area)==(TEST,2) and cpu.get(flag,1)==bytes([0]) and
                cpu.get(sp+4,12)==u32(0x40004)+u32(2)+u32(0),"Floor query inputs")
        dx = (0,60,0,-60)[heading]
        dz = (60,0,-60,0)[heading]
        close(cpu,first,12+dx,500,3+dz)
        close(cpu,second,31+dx,501,-10+dz)
        cpu.put(flag,[found])
        cpu.set_vector(value,0)

    writes = {(WORK+0x6a4,4),(WORK+0x6a8,1)}
    for heading,cache,found,value,threshold in product(range(4),(0,1,2),(0,1),(139,140,141),(0,139,140,141)):
        m.put(DATA+0x24,u32(heading*0x4000))
        m.put(WORK+0x6a4,real(value if cache else -37)+bytes([cache]))
        m.set_vector(-60,0)
        got = m.call(19695,PLAYER,threshold,writes=writes if not cache and found else (),
                     stubs={m.r[3706]:height})
        want = bool(cache or found) and (threshold>140 if threshold else value<140)
        require(got==want and len(m.events)==int(not cache) and
                m.get(WORK+0x6a4,5)==real(value if cache or found else -37)+bytes([cache or found]),
                "Floor threshold or cache lifetime")
    for direct,mask,other,cached,value in product((0,1,2),(0,0x40000),(0,1),(0,1),(139,140,141)):
        found = 1
        m.put(WORK+0x7f0,[direct])
        m.put(WORK+0x9a8,[other])
        m.put(DATA+0x478,u32(mask))
        m.put(WORK+0x6a4,real(value)+bytes([cached]))
        test = direct!=1 and not mask and not other
        ret = m.call(19668,PLAYER,writes=writes if test and not cached else (),stubs={m.r[3706]:height})
        require(ret==int(direct==1 or test and value<140) and len(m.events)==int(test and not cached),
                "Drop gate precedence")


def survey(images):
    rs = lookup(images)
    counts = []
    for g,r in rs.items():
        m = Controls(images[g],g,r)
        for task in (stamina,command,trig,input_policy,actions,masks,floor):
            task(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])==set(CHECK),"Uneven movement tests")
    return {i:(*(rs[g][i] for g in REGIONS),counts[0][i]) for i in CHECK}
