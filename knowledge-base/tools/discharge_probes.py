"""Check the Charge Blade action dispatcher, timed requests and independent contact choices."""
from itertools import product
from actor_probes import jump,load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from bursts_probes import (Burst,lookup as phials,words,bf,byte,PART,MORE,ACT,ARM,CTX,MARK,MAN,SND,REQ,
                           VT,VECTOR,u32,h16,f32,ARENA,zero,const,table)
from region_fixture import measure

STARTS = (12888,19234,19241,19286,19442,19451,19745,22361,22479,22486,22943,22949,22962,22963,22966,24900)
AUX = ARENA+0xe0000
OTHER = MORE+4096
MODE = (45,46,59,60,62,63)


def lookup(images):
    rows = phials(images)
    extra = recover(images,{24900:(0,0x22c),22943:(0,96),22966:(0,248),19286:(0,28)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(extra[reg])
        def val(i,n):
            return load_word(im,r[i]+n)
        r["dispatch"] = r[22943]+100
        for kind,off in zip(MODE,(0x524,0x530,0x614,0x620,0x638,0x644)):
            require(val("dispatch",28+4*kind)==r[22943]+off,"Action dispatcher selection")
            destination = tail(im,r[22943]+off+8)
            require(r.setdefault("action",destination)==destination,"Six selectors share a handler")
        targets(im,r,((22943,44,24318),(22943,64,24318),(22966,0x9c,19442),(22966,0x100,19558),
                      (22966,0x220,19309),(19442,0x7c,24318),(19442,0xb4,19745),(19442,0x148,19745),
                      ("action",24,"step"),("action",80,"done"),("action",0xa8,19451),
                      ("action",0xfc,19338),("action",0x110,19421),("action",0x164,19880),
                      ("action",0x1c4,21488),("action",0x228,19421),("action",0x240,19468),
                      ("action",0x26c,22962),("action",0x3e0,19309),("action",0x400,12888),
                      ("action",0x46c,12904),("action",0x510,4663),("action",0x534,22963),
                      ("action",0x564,22962),("action",0x5b0,4391),("action",0x650,21443),
                      ("action",0x6a0,19309),("action",0x6bc,19558),("action",0x740,22966),
                      ("action",0x74c,22945),(19451,0x58,19906),(19451,0x6c,19906),
                      (22962,0x34,21511),(22962,0x80,21443),(22962,0xe0,21488),(22962,0x10c,4391),
                      (22963,16,21511),(22963,0x50,21449),(22963,0x68,21443),(22963,0x16c,4663),
                      (12888,24,12873),(12873,0x324,22363),(12873,0x338,22361),(22361,12,17055),
                      (22361,60,17053),(12873,0x58c,22481),(12873,0x5a0,22479),(22479,8,17055),
                      (12873,0x5b8,22488),(12873,0x5cc,22486),(22486,12,17055),(22486,0x54,17053)))
        r["after"] = tail(im,r[22943]+0x694)
        r[22949] = tail(im,r["after"]+0x98)
        targets(im,r,(("after",16,"step"),("after",0x40,"done"),("after",0x64,19419),
                      ("after",0x7c,19309),("after",0xd0,19467),(22949,20,21511),
                      (22949,0xa0,21443),(22949,0xcc,4391)))
        r["elements"] = jump(im,r[22486]+0x34)&~1
        targets(im,r,((24900,40,11470),))
        require(val(24900,0x274)==val(22496,0x3ac) and val(24900,0x290)==val(22496,0x3b0)
                and val(24900,0x290)-val(24900,0x274)==120,"Both schedule literals")
        require(val("dispatch",28+4*69)==r[22943]+0x68c,"Next action entry")
        r[19234] = tail(im,r[19309]+8)
        r[19221] = tail(im,r["done"])
        r[24258] = tail(im,r[19221]+4)
        r[21363] = tail(im,r["action"]+0x284)
        r[19461] = tail(im,r["action"]+0x90)
        targets(im,r,((19234,0x2fc,19241),))
        r["charge"] = val(22361,0xe8)
        r["small"] = val(22479,0x70)
        r["array"] = val(22486,0x100)
        require(len({r["charge"],r["small"],r["array"],r["short"],r["phial"],r["burst"]})==6 and
                r[19286]+28==r["done"] and val("action",0x6d4)==r["objects"],"Distinct dispatch paths")
        r["service"] = val("action",0x300)
    return rows

class Charge(Burst):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(service=MAN)
        self.put(VT+132,u32(r[4258]))
        self.put(CTX+0x31a8,words(21,22,23))
        self.put(ACT+0xd4c,f32(13,0,1,1,177))
        self.put(ACT+0x284,f32(0,0,0,0,0,0,1))
        self.put(ACT+20,f32(1))
        self.put(ACT+0x246,h16(0))
        self.put(ACT+0xd60,u32(0))
        self.setup = self.stubs_for(19338,19421,19880,19468,21363,21488,4391,21443,4663)
        self.allow = ((ACT+0xace0,16),(CTX,16),(CTX+0x36e,4),(ARM,1),(ARM+0x1b0,4),
                      (ARM+0x60,4),(ARM+0xf0,4),(ARM+0xa10,4),(ARM+0x514,1))

    def times(self,old,new,delta=1):
        self.put(ACT+0x290,f32(old,0,0,delta))
        self.put(ACT+20,f32(delta))
        self.put(ACT+0xd58,f32(new-old,177))

def ratio(lo,hi,old,end):
    return max(0,min(hi,end)-max(lo,old))/(end-old) if end>old else 0


def clocks(m):
    for lo,hi,old,end in product((1,5,9),(5,9,13),(0,1,4,5,6,9),(0,4,5,9,13)):
        m.singles(lo,hi,old,end)
        m.call(19241)
        require(m.bits()==f32(ratio(lo,hi,old,end)),"Fraction inside a bounded interval")
    for lo,hi,old,end in product((3,6),(6,9),range(2,11),range(2,11)):
        if end<old:
            continue
        m.times(old,end)
        def inside(v,mode):
            return (v>lo if mode==11 else v>=lo) and (v<hi if mode==12 else v<=hi)
        expected = [old<lo<=end,end>=lo,end<lo,lo<=end<=hi,lo<end<=hi,lo<=end<hi,
                    end>=lo,lo<=end<=hi,old<lo,inside(old,9) or inside(end,9),end>=lo and old<=hi,
                    inside(old,11) or inside(end,11),inside(old,12) or inside(end,12),False]
        for mode,answer in enumerate(expected):
            m.singles(lo,hi)
            m.put(AUX,f32(-1))
            ret = m.call(19234,ACT,mode,0,AUX,allow=((AUX,4),))
            frac = 1
            if answer and mode in (9,11,12):
                frac = ratio(lo,hi,old,end)
            if answer and mode==8 and end>lo:
                frac = (lo-old)/(end-old)
            require(ret==int(answer) and m.get(AUX,4)==f32(frac),"Clock relation or fraction")
    for old,advance,delay,step in product((5,6,7),(1,2),(0,0.5,1,2),(1,2)):
        m.times(old,old+advance,step)
        m.put(ACT+0x284,f32(delay))
        m.put(ACT+0x28c,f32(7))
        m.put(ACT+0x29c,f32(1))
        m.singles(7,0)
        ret = m.call(19234,ACT,0,0,0)
        require(ret==int(old<7<=old+advance if not delay else old<7 and delay<step),
                "Delayed first crossing")
    m.put(ACT+0x284,f32(0))
    for end in (6.998,6.9994,6.9996,7.0,7.0001):
        m.times(6,end)
        m.singles(7,0)
        require(m.call(19234,ACT,0,0,0)==int(end>=6.9995),"Near-integer clock correction")
    for threshold,start,advance in product(range(1,12),(0,2),(1,2)):
        m.times(9,9+advance)
        m.put(ACT+0x298,f32(start))
        m.put(ACT+0xd5c,f32(10))
        m.singles(threshold,0)
        accepted = threshold==10 if not start else threshold>9 or start<=threshold<=start+advance-1
        require(m.call(19234,ACT,0,0,0)==int(accepted),"Endpoint clamp or loop split")
    for select,skip in product((0,1),(0,1)):
        m.times(5,6)
        m.put(ACT+0x284,f32(2))
        m.put(ACT+0xd60,u32(skip))
        m.put(ACT+0xd4c,f32(17,0,1))
        m.singles(18 if select else 6,0)
        require(m.call(19234,ACT,0,select,0)==skip,"Alternate layer and ignored delay")
    m.put(ACT+0xd60,u32(0))
    m.put(ACT+0x284,f32(0))

def slots(m):
    r = m.r
    for tag,bit2,bit4 in product((0,1,2,3,0x8002,0x8001),(0,1),(0,2)):
        m.put(ARM+0xf0,words(0x107))
        m.put(ARM+0xa10,f32(42))
        m.call(19451,ACT,tag,bit2,bit4,allow=((CTX+0x370,1),(ARM+0xf0,4),(ARM+0xa10,4)))
        expect = 256+int(tag<32768)+bit2*2+bit4*2
        require(m.word(ARM+0xf0)==expect and m.word(ARM+0xa10)==bf(42 if tag&255==2 else 0)
                and m.get(CTX+0x370,1)==bytes([tag&255]),"Action options")
    for v in (0,1,2,4,128,255):
        byte(m,CTX+0x9402,v)
        require(m.call(19286,ACT)==int(bool(v)),"Separate context predicate")
    for one,two,flags,mask in product((0,1,2,255),(0,1,2,3,255),range(4),range(4)):
        for n,x in enumerate((one,two)):
            at = ARM+0x358+152*n
            m.put(at+5,bytes([(flags>>n)&1,x]))
            byte(m,at+0x95,(mask>>n&1)*64)
        expect = any((flags&mask)&(1<<n) and x!=255 for n,x in enumerate((one,two)))
        require(m.call(19745,ACT)==int(expect),"Any qualifying flag on the two markers")
    for a,b in product((0,1,2,3,4,5,6,255),repeat=2):
        for n,x in enumerate((a,b)):
            at = ARM+0x358+152*n
            m.put(at+5,bytes([1,x]))
            m.put(at+48,words(0))
        ret = m.call(19442,ACT,stubs=m.stubs_for(24318))
        require(ret==max((x for x in (a,b) if x!=255),default=255),"Larger accepted byte")
    for which,value,n,flags,override in product((0,18,19,270),(0,2),(2,3,4,6),range(4),(0,1)):
        for j in (0,1):
            at = ARM+0x358+152*j
            m.put(at+5,bytes([1,value]))
            m.put(at+48,u32((flags&1)<<18))
            byte(m,at+0x95,64*(flags>>1))
        m.put(ARM+0xbc,h16(n))
        m.put(ARM+0x800,words(override,2))
        hooks = {r[24318]:lambda cpu,a,b,c,d:int(b==which)}
        ret = m.call(19442,ACT,stubs=hooks)
        new = value
        if not new and which in (18,270) and not flags:
            new = 2
        if new==2 and which==19 and n%3==0:
            new = 0
        if not new and override and not flags:
            new = 2
        require(ret==new,"Selection changes after the slot pass")
    m.put(ARM+0x800,words(0,0))
    m.put(ARM+0xbc,h16(0x1234))

def cues(m):
    r = m.r
    for k,v,alt,latched in product((7,19,29,34,45,46,59,60,61),range(7),(0,1),(0,32,64)):
        m.put(ARM+0xe8,u32(latched))
        m.put(CTX+0x372,h16(k))
        m.singles(55)
        hooks = {r[19442]:const(v),r[4258]:const(alt),r[19558]:zero,r[19309]:const(1)}
        m.call(22966,ACT,stubs=hooks,allow=((ARM+0xe8,4),))
        calls = []
        old = latched
        simple = k in (45,46,59,60)
        higher = k in (7,19,29,34)
        tag = 64 if k in (7,19,29) else 0
        if not old&32 and v<=5:
            old |= 32
            if v in (3,4):
                ident = 14 if simple else (17 if higher else 14) if alt else 19 if higher else 15
            elif simple:
                ident = 13
            else:
                ident = 15 if v==2 and not alt else 0
            if ident:
                calls.append(ident|tag)
        if not old&96:
            old |= 64
            calls.append(18 if tag else 15)
        require(m.word(ARM+0xe8)==old and [x[1] for x in m.events_of(19558)]==calls,
                "Early and fallback requests")
    m.put(ARM+0xe8,u32(0))
    for v,flag in product(range(4),(0,1,2)):
        byte(m,ARM+0x16c,flag)
        m.call(22962,ACT,v,stubs=m.setup)
        require(len(m.events_of(21488))==len(m.events_of(4391))==int(v==0)
                and len(m.events_of(21443))==int(v==1),"Setup service and later attachment")
        if v==1:
            p = m.events_of(21443)[0][1]
            require(m.get(p+6,4)==h16(16)+h16(23) and m.word(p+16)==(8 if flag==1 else 4)
                    and m.word(p+92)==CTX+0x5bf8,"Attached point on the blade")
    for mask,result in product((0,512),(0,OTHER)):
        m.put(CTX+0x478,words(mask))
        m.put(OTHER+0x274,words(4)+bytes(16))
        m.put(ACT+0xb0,f32(1,0,0,0,0,1,0,0,0,0,1,0,2,4,6,1))
        m.call(22963,ACT,stubs={r[21443]:const(result),r[4663]:zero},allow=((OTHER+0x274,20),))
        a,p,_,_ = m.events_of(21443)[0]
        require(a==MAN and m.get(p+6,4)==h16(16)+h16(24) and m.get(p+12,8)==words(4,2)
                and m.word(p+24)==(3 if mask else 0) and m.word(p+92)==ACT,"Actor-local effect")
        require(len(m.events_of(4663))==int(bool(result)) and m.get(OTHER+0x274,20)==
                (words(6)+f32(30,0,250,0) if result else words(4)+bytes(16)),"Activation gate")

def types(m):
    r = m.r
    for skill in (0,121,277,122):
        m.put(ARM+0x514,bytes([4,99]))
        m.call(22943,ACT,stubs={r[24318]:lambda cpu,a,b,c,d:int(b==skill)},allow=((ARM,1),(ARM+0x515,1)))
        require(m.get(ARM,1)==bytes([1]) and m.get(ARM+0x514,2)==bytes([4,5+int(skill in (121,277))])
                and len(m.events)==(1 if skill==121 else 2),"Capacity and unchanged load")
    for tag in (0,1,4,5,11,255):
        m.put(REQ,words(ACT,tag+0x12340800,VECTOR))
        hooks = {r[4258]:const(14)}
        ret = m.call(22361,PART,REQ,allow=m.reset(),stubs=hooks)
        require(ret==PART and m.word(PART)==r["charge"] and m.get(PART+0xfd,1)==bytes([tag])
                and m.word(PART+0x26c)==14 and m.get(PART+256,16)==m.get(PART+288,16)==f32(1,3,5,0)
                and m.get(PART+0x130,2)==bytes([6,1]),"Type 11 source identity")
        m.call(22479,PART,REQ,allow=m.reset())
        require(m.word(PART)==r["small"] and m.get(PART+0xfd,1)==bytes([tag]) and
                m.get(PART+0x130,2)==bytes([8,3]) and m.get(PART+0x138,2)==bytes([2,2])
                and m.word(PART+0xf8)&1,"Type 25 ownership")
        hooks[r["elements"]] = const(PART+0x288)
        m.call(22486,PART,REQ,stubs=hooks,allow=m.reset())
        require(m.word(PART)==r["array"] and m.get(PART+0xfd,1)==bytes([tag])
                and m.get(PART+0x26c,4)==words(0x12340008) and m.word(PART+0x270)==14
                and m.get(PART+0x100,16)==f32(13,17,19,0) and m.get(PART+0x110,12)==words(21,22,23)
                and m.get(PART+0x278,16)==f32(1,3,5,0) and
                m.events_of("elements")[0][2:]==(16,6),"Different owner and six-element request")
        for success in (0,1):
            allow = m.reset()
            hooks = {r[22363]:const(PART*success),r[4258]:const(14),r[12557]:const(1)}
            ret = m.call(12888,MAN,ACT,tag,stubs=hooks,allow=allow)
            require(ret==PART*success and m.events[0][1]==712 and (r[22361] in m.trace)==bool(success)
                    and (m.get(PART+0xfd,2)==bytes([tag,11]) if success else not m.writes),
                    "Separate type 11 selector")
    for kind,allocator,size,key in ((25,22481,648,"small"),(26,22488,760,"array")):
        for success in (0,1):
            hooks = {r[allocator]:const(PART*success),r[4258]:const(14),r[12557]:const(1),
                     r["elements"]:const(PART+0x288)}
            ret = m.call(12873,MAN,kind,REQ,stubs=hooks,allow=m.reset())
            require(ret==PART*success and m.events[0][1]==size and
                    (m.word(PART)==r[key] and m.get(PART+0xfe,1)==bytes([kind]) if success else not m.writes),
                    "Alternate selector control")
    require(m.summary.pop(12873)==4,"Separate factory controls")

def placement(m):
    r = m.r
    first = table(m,22496,0x3ac)
    page = first&~4095
    workspace = table(m,24900,0x254)
    require(page>=m.end and first+240<=page+4096<=m.after,"Local non-code data page")
    m.data(workspace,256)
    # Only the guest copy of this non-code page can receive schedule writes.
    m.uc.mem_protect(page,4096,m.lib.UC_PROT_READ|m.lib.UC_PROT_WRITE)
    before = m.get(first,240)
    for k in range(2):
        if k:
            for j in range(12):
                for d in (4,8):
                    m.bind(first+20*j+d,bf(-777))
        m.call(24900,stubs={r[11470]:const(AUX)},allow=((AUX,4),(workspace,256),(first,240)))
        require(m.word(AUX)==table(m,24900,0x240) and m.events[0][4]==704,"Registered size and class")
        seen = {q+x for q,n in m.writes if first<=q<first+240 for x in range(n)}
        require(seen=={first+20*j+d for j in range(12) for d in range(4,12)},"Only planar inputs")
        for j in range(12):
            pt = (0,70+100*j) if j<6 else ((0,100),(80,220),(-80,220),(-120,340),(120,340),(0,340))[j-6]
            old = before[20*j:20*j+20]
            require(old[4:12]==bytes(8) and m.get(first+20*j,20)==old[:4]+f32(*pt)+old[12:],
                    "Initialized offset pair without disturbing the other fields")
    m.uc.mem_protect(page,4096,m.lib.UC_PROT_READ)

def handler(m):
    r = m.r
    count = 0
    for k,step,complete,old in product(MODE,(0,1,2),(0,4),(37,51,65,106,107,108,109,110,111)):
        count += 1
        m.times(old,old+1)
        m.put(CTX+0x371,bytes([4])+h16(k))
        byte(m,CTX+5,step)
        byte(m,CTX+6,19)
        byte(m,ARM+0x514,3)
        m.put(ACT+0x246,h16(complete))
        hooks = {**m.setup,**m.stubs_for(12888,12904,22966,22945,19461,19558,22962,22963)}
        m.call("dispatch",ACT,stubs=hooks,allow=m.allow)
        run = step==1 and not complete
        create = run and k==59 and old==107
        previous = 3 if step==0 and k==59 else 19
        loaded = 0 if create else 2 if run and k==46 and old==37 else 3
        require(r["action"] in m.trace and m.word(ARM+0x1b0)==bf(4)
                and m.get(CTX+5,2)==bytes([step or 1,previous])
                and m.get(ARM+0x514,1)==bytes([loaded]),"Handler mode, count copy and consumption")
        require(len(m.events_of(12888))==len(m.events_of(12904))==int(create)
                and len(m.events_of(22945))==int(run and k not in (59,60))
                and len(m.events_of(22963))==int(run and k==59 and old==108)
                and len(m.events_of(22962))==int(k==59 and (step==0 or run and old==110)),
                "Mode-specific timing points")
        if create:
            require(m.events_of(12888)[0][:3]==(MAN,ACT,11) and m.events_of(12904)[0][0:2]==(MAN,ACT),
                    "One fixed request before the selected subtype")
    m.put(ACT+0x246,h16(0))
    require(m.summary.pop("dispatch")==count,"Dispatcher control count")

def linked(m):
    r = m.r
    runs = steps = issued = 0
    for choice,n,yaw,step,rep in product((0,1,2),range(7),(0,0x4000),(1,5),(0,1)):
        runs += 1
        m.times(107,108)
        m.put(CTX+0x371,bytes([4,59,0]))
        m.put(CTX+5,bytes([0,17]))
        m.put(CTX+36,words(yaw))
        m.put(CTX+0x36e,h16(4))
        byte(m,ARM+0x16c,choice)
        byte(m,ARM+0x514,n)
        byte(m,ARM+0x9a8,0)
        byte(m,ACT+0xace0,0)
        m.put(ARM+0x1f8,words(0))
        m.put(AUX,bytes(712))
        allow = m.allow+m.reset()+((AUX,712),(MORE,696))
        m.call("dispatch",ACT,stubs=m.setup,allow=allow)
        require(m.get(CTX+5,2)==bytes([1,n]) and m.get(ARM+0x514,1)==bytes([n]),"Copy before spending")
        byte(m,ARM+0x514,1 if n!=1 else 2)
        hooks = {**m.setup,**m.build,r[22363]:const(AUX),r[4258]:const(rep)}
        del hooks[r[24320]]
        m.call("dispatch",ACT,stubs=hooks,allow=allow)
        variant = 4 if choice==1 else 5
        require(m.trace.count(r[12904])==m.trace.count(r[12888])==1 and
                m.trace.index(r[12888])<m.trace.index(r[12904]) and r[22945] not in m.trace
                and r[12903] not in m.trace and r[22486] not in m.trace and
                m.word(AUX)==r["charge"] and m.get(AUX+0xfd,2)==bytes([11,11]) and
                m.word(PART)==r["phial"] and m.get(PART+0xfd,2)==bytes([variant,28])
                and m.get(PART+0x294,2)==bytes([0 if rep else 2,n]) and
                m.get(ARM+0x514,1)==bytes(1) and m.get(CTX+0x36e,2)==bytes(2),
                "Single choice and snapshot after spending")
        hooks.update({**m.emit,r[22298]:const(MORE),**m.stubs_for(22959,22961)})
        del hooks[r[12946]]
        m.put(PART+20,f32(step))
        target = (0,18,20,38,40,42) if variant==4 else (0,9,18,27,36,45)
        wait = 40 if rep else 46 if variant==4 else 0
        expected = max(1,(wait+step-1)//step)
        first = expected
        finished = []
        for number in range(1,96):
            steps += 1
            m.put(MORE,bytes(696))
            m.call("phial_start" if number==1 else 22497,PART,stubs=hooks,allow=allow)
            j = len(finished)
            stop = number>=first and j==n
            send = not stop and number>=expected
            require(m.trace.count(r[12946])==m.trace.count(r[22296])==int(send)
                    and len(m.events_of(3703))==int(send)*2
                    and m.get(PART+0xf1,1)==bytes([2 if stop else 1]),"Per-update budget and ground misses")
            if stop:
                break
            if send:
                x,z = ((0,100),(80,220),(-80,220),(-120,340),(120,340),(0,340))[j] if variant==4 else (0,70+100*j)
                pos = (201+z,3,5-x) if yaw else (1+x,3,205+z)
                require(m.word(MORE)==r["burst"] and m.get(MORE+0xfd,2)==bytes([242-variant,3])
                        and m.get(MORE+256,16)==f32(*pos,0) and m.get(MORE+0x130,2)==bytes([6,3])
                        and m.word(MORE+0x134)==ACT,"Initialized schedule position and child")
                issued += 1
                finished.append(number)
                if j+1<n:
                    expected = max(number+1,first-1+(target[j+1]+step-1)//step)
            require(m.get(PART+0x26e,1)==bytes([n-len(finished)]),"One count spent per request")
        require(len(finished)==n and stop,"Bounded end of sequence")
    require(m.summary.pop("dispatch")==runs*2 and m.summary.pop("phial_start")==runs and
            m.summary.pop(22497)==steps-runs and runs==168 and issued==504 and steps==4968,"Independent linked totals")
    return steps

def later(m):
    r = m.r
    for v in range(6):
        m.call(22949,ACT,v,stubs=m.setup)
        p = m.events_of(21443)[0][1]
        require(m.get(p+6,4)==h16(16)+h16(6) and m.word(p+16)==(1<<v if v<5 else 0xffffffff)
                and m.word(p+92)==CTX+0x5bf8 and m.events_of(4391)==[(SND,5,76,ACT)],
                "Later blade request and alternate mask")
    for stage,complete,old in product(range(4),(0,4),(46,47,48)):
        m.times(old,old+1)
        m.put(CTX+0x371,bytes([4,69,0]))
        byte(m,CTX+5,stage)
        m.put(ACT+0x246,h16(complete))
        m.call("dispatch",ACT,stubs={**m.setup,**m.stubs_for(19419),r[19467]:const(1)},allow=m.allow)
        ok = stage==2 and old==47
        require(r["after"] in m.trace and (r[22949] in m.trace)==ok and r[12904] not in m.trace
                and len(m.events_of(19419))==int(stage==2 and bool(complete)),
                "Different follow-up and 48 crossing")
    require(m.summary.pop("dispatch")==24,"Later action controls")
    m.put(ACT+0x246,h16(0))


def survey(images):
    return measure(images,lookup,STARTS,Charge,(clocks,slots,cues,types,placement,handler,later,linked))
