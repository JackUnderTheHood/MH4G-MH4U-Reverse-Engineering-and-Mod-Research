"""Separate two emitter tables, a type-three child and the two attached shield requests."""
from itertools import product
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from ordnance_probes import (Child,words,byte,bf,PART,MORE,ACT,ARM,CTX,MARK,MAN,SND,TBL,REQ,
                             LINK,VT,u32,h16,f32,ARENA,zero,const,lookup as carriers)
from region_fixture import measure

STARTS = (12880,12903,12904,12946,22289,22290,22293,22294,22296,22489,22490,22493,
          22496,22497,22499,22500,22501,22502,22945,22948,22955,22958,22959)
VECTOR = ARENA+0xc0000
MAT = ARENA+0xc1000
TGT = ARENA+0xd0000


def lookup(images):
    rows = carriers(images)
    scans = recover(images,{12903:(0,60),12946:(0,116),22945:(0,320),22948:(0,236),22958:(0,148)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(scans[reg])
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,((22945,0x6c,15831),(22945,0xd4,12904),(12904,0x54,12873),(12903,0x30,12873),
                      (12946,0x68,12880),(12880,0x78,12873),(22948,20,21511),(22948,0x88,4391),
                      (22948,0xb0,4391),(22948,0xe0,21443),(22958,0x28,21511),(22958,0x88,21443),
                      (12873,0x1c4,22298),(12873,0x1d8,22296),(12873,0x5e4,22495),(12873,0x5f8,22493),
                      (12873,0x610,22504),(12873,0x624,22502),(22296,12,17055),(22296,0x3c,17053),
                      (22296,0x150,22289),(22289,0x17c,12880),(22289,0x1a0,12946),(22289,0x1c0,12944),
                      (22289,0x1e4,12945),(22296,0x168,22955),(22493,12,17055),(22493,0x40,17053),
                      (22502,16,17055),(22502,0x44,17053),(22502,0x84,19205),(22502,0x124,10203),
                      (22502,0x130,10202),(22502,0x664,24320),(22502,0x6c0,21449),(22502,0x6d0,22955)))
        for kind,step in ((3,0x1bc),(27,0x5dc),(28,0x608)):
            require(val(12873,28+4*kind)==r[12873]+step,"Carrier dispatch")
        r["burst"],r["short"],r["phial"] = val(22296,0x17c),val(22493,0xc0),val(22502,0x3f4)
        r[22290],r[22489],r[22490] = val("burst",88),val("short",88),val("short",92)
        r["phial_start"],r[22497] = val("phial",88),val("phial",92)
        r[22496] = tail(im,r[22497]+0xc0)
        require(r["phial_start"]==r[22496]+0x3e0 and len({r["burst"],r["short"],r["phial"]})==3,
                "Nested boundary and unique identities")
        targets(im,r,((22489,0x3c,21462),(22489,0x240,17052),(22490,0x50,15867),(22490,0x105c,12903),
                      (22490,0x1138,12903),(22497,0x50,22499),(22497,0xcc,17044),(22497,0xec,22498),
                      (22499,0x30,19205),(22496,0x30,17044),(22496,0x6c,17036),(22496,0xdc,10203),
                      (22496,0xe8,10202),(22496,0x170,13492),(22496,0x19c,13478),(22496,0x244,17045),
                      (22496,0x270,3703),(22496,0x2b8,12946),(22496,0x2c4,21504),(22496,0x308,22500),
                      (22496,0x31c,19985),(22496,0x368,21441),(22496,0x384,19558),(22496,0x390,22501),
                      (22496,0x440,21504),(22496,0x55c,21442),(22496,0x608,22959),(22496,0x808,4666),
                      (22496,0x850,22961),(22959,0x38,19547),(22290,0x68,17052),(22290,0x448,22961),
                      (22290,0x4b8,22959),(22290,0x5a8,22959),(22290,0x608,22294),(22290,0x614,22293),
                      (22293,0x64,4411),(22293,0x90,4662),(22294,0x448,21441),(22294,0x560,22248)))
        require(tail(im,r[22293]+224)==tail(im,r[22501]+0x184)==r[4666] and
                val(22496,0x3cc)==val(22945,0x140)==r["objects"] and
                val(22948,0xf4)==val(22958,0x98)==val(22496,0x3dc)==r["effects"] and
                val(22948,0xf0)==val(22501,0x1a8)==r["sound"],"Request services")
        r["ground"] = val(22496,0x3bc)
    return rows


class Burst(Child):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(ground=LINK)
        self.put(VT+172,u32(r[4258]))
        self.put(VT+84,u32(r[4258]))
        self.put(TGT,words(VT,1))
        self.put(ARM+0x98c,words(TGT,REQ+256))
        self.put(ARM+0x998,f32(11,13,17,0))
        self.put(REQ+256,words(-3))
        self.put(VECTOR,f32(1,3,5,7))
        self.put(CTX+0x3198,f32(13,17,19))
        self.put(CTX+0x36e,h16(3))
        self.put(CTX+0x478,u32(0x200))
        self.put(TBL,bytes(512))
        self.construct = self.stubs_for(19205,4258,24320)
        self.build = {**self.construct,r[12557]:const(1)}
        self.build.update({r[i]:const(PART) for i in (22298,22495,22504)})
        self.emit = self.stubs_for(12946,19985,21441,19558,4666,13492,13478,3703)
        self.impact = self.stubs_for(17052,19558,22959,22961,22294,22293)

    def seed(self,k):
        allow = self.reset()
        byte(self,PART+0xfd,k)
        byte(self,PART+0x130,6)
        self.put(PART+0x134,u32(ACT))
        self.put(PART+256,f32(1,3,5,0))
        self.put(PART+0x29c,u32(TGT))
        return allow

def table(m,k,at):
    return m.word(m.r[k]+at)


def send(m):
    r = m.r
    for on,slot,ptr,live,mode,flag in product((0,1),(-1,0,1,2),(0,TGT),(0,1),(0,1,2),(0,1,2)):
        byte(m,ACT+0xace0,on)
        for j in (0,1):
            byte(m,ARM+0x35d+152*j,1 if slot in (j,2) else 2)
        m.put(ARM+0x98c,u32(ptr))
        byte(m,ARM+0x16c,flag)
        sent = []
        def submit(cpu,a,b,c,d):
            sent.append((a,b,c,d,cpu.stack(),cpu.get(cpu.stack(1),16)))
            return 0
        m.call(22945,ACT,mode,stubs={r[15831]:const(live),r[12904]:submit},allow=((ACT+0xace0,1),))
        sub = mode*2+int(flag!=1) if mode<2 else 0
        ok = bool(on and slot!=-1 and ptr and live)
        count = int(bool(on and slot!=-1 and ptr))*(2 if slot==2 and not live else 1)
        require(len(m.events_of(15831))==count and sent==[(MAN,ACT,sub,TGT,0xfffffffd,f32(11,13,17,0))]*ok
                and m.get(ACT+0xace0,1)==bytes([on-int(ok)]),"First accepted attachment and owner latch")
    for i,act,k in product((12903,12904),(0,ACT),(0,1,4,5,0x102)):
        stack = (VECTOR,) if i==12903 else (0xfffffffe,VECTOR)
        ret = m.call(i,MAN,act,k,TGT+0x1234,stack=stack,stubs={r[12873]:const(MARK)})
        require(ret==(MARK if act else 0) and len(m.events)==int(bool(act)),"Missing owner")
        if act:
            a,b,p,_ = m.events_of(12873)[0]
            require((a,b,m.get(p,5))==(MAN,27+int(i==12904),words(ACT)+bytes([k&255])),"Two selectors")
            if i==12903:
                require(m.get(p+6,6)==h16(0x1234)+u32(VECTOR),"Indirect position")
            else:
                require(m.get(p+8,24)==words(TGT+0x1234,-2)+f32(1,3,5,0),"Inline position")

def shorter(m):
    r = m.r
    byte(m,CTX+0x314c,9)
    for k in (0,1,4,5,6,255):
        m.put(REQ,words(ACT,0x80340000|k,VECTOR))
        ret = m.call(22493,PART,REQ,allow=m.reset())
        require(ret==PART and m.word(PART)==r["short"] and m.get(PART+0xfd,1)==bytes([k]) and
                m.word(PART+0x134)==ACT and m.get(PART+0x138,2)==bytes([1,1]) and
                m.word(PART+0x26c)==0x8034 and m.get(PART+0x278,16)==f32(1,3,5,0) and
                m.get(PART+0x100,16)==f32(13,17,19,0) and m.get(PART+0x130,2)==bytes([9,3]),
                "Separate type 27 initialization")
        p = table(m,22489,0x3f0)
        if k<=5:
            m.bind(p+2*k,0x3412)
        m.call(22489,PART,allow=((PART,672),),stubs=m.stubs_for(21462))
        require(m.get(PART+0xf1,1)==bytes([2]) and
                [a[:3] for a in m.events_of(21462)]==[(MAN,18,52)]*int(k<=5),"Type 27 start failures")
    for ptr,ret,t in product((0,ACT),(0,1),(-1,0,1,3,8)):
        allow = m.seed(2)
        m.put(PART+0x134,u32(ptr))
        byte(m,PART+0xf2,2)
        m.put(PART+0x13c,f32(t))
        m.put(PART+20,f32(3))
        m.call(22490,PART,allow=allow,stubs={r[15867]:const(ret)})
        state = 3 if not ptr or ret else 2
        remain = t if state==3 else 0
        require(m.get(PART+0xf1,1)==bytes([state]) and m.get(PART+0x120,16)==f32(1,3,5,0)
                and m.word(PART+0x13c)==bf(remain) and len(m.events)==int(bool(ptr)),
                "Owner loss and forced stop")

def longer(m):
    r = m.r
    byte(m,CTX+6,5)
    for rep,num in product((0,1),(-3,0,1,2,3,4,5,32767)):
        m.put(CTX+0x36e,h16(num&65535))
        expected = (6 if rep else 3) if 1<=num<=4 else 0
        require(m.call(22955,ACT,stubs={r[4258]:const(rep)})==expected,"Signed state and caller class")
    m.put(CTX+0x36e,h16(3))
    early = [59,69]
    late = [65,66,67,72,73,2,30,43,24]
    for k,ref,yaw in product(range(6),(2,255),(0,0x4000)):
        for rep,match in product((0,1),[0]+early+late):
            m.put(CTX+36,u32(yaw))
            m.put(REQ,words(ACT,k,TGT,ref)+f32(22,24,28,1))
            def service(cpu,a,b,c,d):
                return int(c==match)
            use = k in (4,5)
            def query(cpu,a,b,c,d):
                return rep if a==ACT else 0
            hooks = {**m.construct,r[4258]:query,r[24320]:service}
            ret = m.call(22502,PART,REQ,stubs=hooks,allow=m.reset())
            point = ((201,3,5) if yaw else (1,3,205)) if use else (22,24,28)
            profile = int(match in late) if rep else 2*int(use)
            def until(ids):
                return ids[:ids.index(match)+1] if match in ids else ids
            require([a[2] for a in m.events_of(24320)]==until(early)+until(late)*rep and
                    len(m.events_of(19205))==int(not use and ref!=255) and
                    len(m.events_of(4258))==2+int(not use and ref==255),"Independent service gates")
            require(ret==PART and m.word(PART)==r["phial"] and m.get(PART+0x100,16)==f32(*point,0)
                    and m.word(PART+0x288)==(255 if use else ref) and m.word(PART+0x29c)==(0 if use else TGT)
                    and m.get(PART+0x130,2)==bytes([6,3]) and m.get(PART+0x138,2)==bytes(2)
                    and m.word(PART+0x28c)==(6 if rep else 3) and m.word(PART+0x290)==3*int(use)
                    and m.get(PART+0x294,2)==bytes([profile,5*int(match in early)]) and
                    m.word(PART+0x2a4)==yaw,"Type 28 handling of local and target input")
    m.put(CTX+36,u32(0))
    for k,ref,ptr in product(range(6),(2,255),(0,MAT)):
        allow = m.seed(k)
        m.put(PART+0x2b0,f32(1,2,4,0))
        m.put(PART+0x288,u32(ref))
        m.put(MAT,f32(3,5,7,0,2,6,9,0,8,10,11,0,-1,-2,-3,1))
        m.call(22499,PART,allow=allow,stubs={r[i]:const(ptr) for i in (19205,4258)})
        skip = k in (4,5)
        require(len(m.events)==int(not skip) and m.get(PART+0x100,16)==
                (f32(1,3,5,0) if skip or not ptr else f32(38,55,66,0)),"Forward coordinate frame")
    m.put(MAT,f32(2,0,0,0,0,1,0,0,0,0,4,0,2,4,8,1))
    for k,ref in product(range(4),(2,255)):
        m.put(REQ,words(ACT,k,TGT,ref)+f32(22,24,28,0))
        def frame(cpu,a,b,c,d):
            return MAT if a==TGT else 0
        hooks = {**m.construct,r[19205]:frame,r[4258]:frame}
        m.call(22502,PART,REQ,stubs=hooks,allow=m.reset())
        require(m.get(PART+0x2b0,16)==f32(10,20,5,0),"Inverse local coordinates")
        m.put(MAT+48,f32(4,6,10,1))
        m.call(22499,PART,stubs=hooks,allow=((PART,704),))
        require(m.get(PART+0x100,16)==f32(24,26,30,0),"Follow a moving attachment")
        m.put(MAT+48,f32(2,4,8,1))

def attached(m):
    r = m.r
    for i,num,flag,alt in product((22948,22958),(-1,0,1,2,3,4,5),(0,1,2),(0,1)):
        byte(m,ARM+0x16c,flag)
        m.put(CTX+0x36e,h16(num&65535))
        m.call(i,ACT,alt,stubs=m.stubs_for(4391,21443))
        ok = i==22948 or num in (3,4)
        require(m.events_of(4391)==[(SND,5,85+alt,ACT)]*int(i==22948)
                and len(m.events_of(21443))==int(ok),"Two shield request gates")
        if ok:
            man,p,_,_ = m.events_of(21443)[0]
            tag = 25 if i==22948 else 28
            mask = (2 if flag==1 else 1)*(4 if alt and tag==25 else 1)
            require(man==MAN and m.get(p+6,4)==h16(16)+h16(tag) and m.get(p+12,8)==words(1,mask)
                    and m.get(p+92,8)==words(CTX+0x6cf0,0),"Attached anchor and low bits")
    m.put(CTX+0x36e,h16(3))
    for gate,mode,num in product((0,256,512,1024),range(9),(1,20,31,101)):
        m.put(ARM+0x1f8,u32(gate))
        m.put(MORE,words(0x1234beef))
        def supply(cpu,a,b,c,d):
            require(a==ACT and b==TBL and d==0,"Input service")
            cpu.uc.mem_write(c,u32(num))
            return 0
        m.call(22959,ACT,mode,TBL,MORE,stubs={r[19547]:supply},allow=((MORE,2),))
        val = num if mode==0 or mode>6 else num*27//20 if mode<=3 else num//2
        blocked = bool(gate&768)
        require(len(m.events)==int(not blocked) and m.word(MORE)==0x12340000+(0xbeef if blocked else val),
                "Excluded state leaves halfword untouched")
    m.put(ARM+0x1f8,words(0))
    for k,n,(lo,hi) in product(range(7),(0,1,2,127),[(x,0) for x in (0,16,32,64,128,512,48)]+[(16,8)]):
        m.seed(k)
        byte(m,PART+0x26e,n)
        m.put(PART+0x280,words(lo,hi))
        key = lo if not hi else -1
        bit = {16:4,32:16,64:8,128:64,512:32}.get(key)
        mask = ((bit<<(8 if n==1 else 0)) if bit else (1<<(31 if n==1 else 30))) if k==4 else 0
        if k==5:
            mask = 2 if n==1 else 1
        require(m.call(22500,PART)==mask,"Subtype, both input words and remaining count")
        cue = {16:382,32:384,64:381,128:380,512:383}.get(key,385)
        first = {16:372,32:374,64:371,128:370,512:373}.get(key,385)
        call = (first,391,cue,392,cue,392,0)[k]
        m.call(22501,PART,VECTOR,stubs=m.stubs_for(4666))
        require(m.events_of(4666)==[(SND,call,VECTOR,6)]*int(k<6),"Alternate sound request")

def starter(m):
    r = m.r
    count = 0
    for k,profile,grant in product(range(6),(0,1,2),(0,1)):
        allow = m.seed(k)
        m.put(PART,u32(r["phial"]))
        m.put(PART+0x294,bytes([profile,4]))
        m.bind(table(m,22496,0x718)+2*k,0x220f)
        m.bind(table(m,22496,0x708)+8*k,0x0702)
        hooks = {**m.stubs_for(22959,22961,4663,4666,22497),r[21442]:const(grant)}
        m.call("phial_start",PART,stubs=hooks,allow=allow)
        count += 1
        attached = k<4
        stop = attached and not grant
        time = 40 if not profile else 2 if profile==1 else 46 if k==4 else 0
        require(m.get(PART+0x26e,1)==bytes([7 if attached else 4]) and m.word(PART+0x13c)==bf(time)
                and m.get(PART+0xf1,1)==bytes([2 if stop else 1])
                and m.word(PART+0x298)==(0 if attached else bf(3))
                and len(m.events_of(22497))==int(not stop) and len(m.events_of(21442))==int(attached),
                "First delay, count and immediate update from the nested start")
        if attached:
            _,p,_,_ = m.events_of(21442)[0]
            require(m.get(p+6,4)==h16(15)+h16(34) and m.word(p+0x5c)==PART,"Rebased attachment")
        require(len(m.events_of(22959))==int(not stop and k%2==0) and
                len(m.events_of(22961))==int(not stop and k%2==1),"Split option sources")
    require(m.summary.pop("phial_start")==count,"Count the interior control separately")
    for k,state,n,hold in product(range(6),(0,1,2,3,9),(1,2,3),(0,3)):
        allow = m.seed(k)
        m.put(TGT+4,u32(state))
        byte(m,PART+0xf2,1)
        byte(m,PART+0x26e,n)
        m.put(PART+0x1c0,f32(hold))
        m.put(PART+0x288,u32(4))
        m.bind(table(m,22497,0x174)+8*k+4,bf(12))
        m.call(22497,PART,stubs=m.stubs_for(19205,22496),allow=allow)
        attached = k<4
        ok = state&7 in (1,2)
        step = attached and ok and not hold
        stop = attached and not ok or step and n==1
        time = 12+8*int(n==2) if step and n>1 else 0
        require(len(m.events_of(22496))==int(not attached)
                and len(m.events_of(19205))==int(attached and ok)
                and m.get(PART+0xf1,1)==bytes([2 if stop else 0]) and m.word(PART+0x13c)==bf(time)
                and m.word(PART+0x29c)==(0 if attached and not ok else TGT)
                and m.get(PART+0x26e,1)==bytes([n-int(step)]),"Target validity, wait and tail transfer")
    m.put(TGT+4,u32(1))

def sequence(m):
    r = m.r
    for k,state,n,time,yaw in product((4,5),(0,1,2),(-1,0,1,2,3,4),(0,1,2,4),(0,0x4000)):
        allow = m.seed(k)
        index = (3-n)&255
        cue = table(m,22496,0x3b0 if k==4 else 0x3ac)+20*index
        for j,val in enumerate((bf(2),bf(12),bf(15),int(n%2),bf(3))):
            m.bind(cue+4*j,val)
        base = table(m,22496,0x3c4)
        check = n==2
        for j,val in enumerate((bf(5 if check else 0),0,0,0)):
            m.bind(base+4*j,val)
        m.put(PART+0x114,u32(yaw))
        m.put(PART+0x298,f32(9))
        m.put(PART+0x13c,f32(time))
        m.put(PART+20,f32(2))
        byte(m,PART+0x295,3)
        byte(m,PART+0x26e,n)
        byte(m,PART+0xf2,state)
        byte(m,PART+0x280,16)
        # Capture the stack while it is live, before the next request reuses it.
        rows = []
        def capture(cpu,a,b,c,d):
            rows.append((a,b,c,cpu.get(d,16),cpu.stack(),cpu.stack(1)))
            return 0
        m.call(22496,PART,stubs={**m.emit,r[12946]:capture},allow=allow)
        open_gate = state==1 or state==0 and time<=2
        issue = open_gate and n>0
        pt = f32(16,9,-7,0) if yaw else f32(13,9,20,0)
        expect = (0 if time<=2 else time-2) if not state else time
        require(rows==[(MAN,ACT,238 if k==4 else 237,pt,6,0)]*int(issue)
                and m.get(PART+0x26e,1)==bytes([(n-int(issue))&255]) and
                m.word(PART+0x13c)==bf(expect+2*int(issue))
                and m.get(PART+0xf1,2)==bytes([2*int(open_gate and n<=0),1 if open_gate else state]),
                "Signed count, byte wrap, delay and emission")
        require(len(m.events_of(3703))==int(issue and check) and len(m.events_of(21441))==int(issue)
                and len(m.events_of(4666))==int(issue)
                and [x[:3] for x in m.events_of(19558)]==[(ACT,86,0)]*int(issue and n%2),"Secondary services")
        if issue:
            _,p,_,_ = m.events_of(21441)[0]
            lo = (1024 if n==1 else 4) if k==4 else (2 if n==1 else 1)
            require(m.get(p+6,4)==h16(16)+h16(27) and m.get(p+12,8)==words(384,lo)
                    and m.get(p+40,16)==pt and m.get(p+72,16)==f32(3,3,3,0),"Effect request and position")

def audiovisual(m):
    r = m.r
    for k,mode,ident in product((197,222,237,238),(0,1,2,3,4,5),(-1,0,910)):
        m.seed(k)
        q = table(m,22293,0xe4)+k*8
        m.bind(q,mode)
        m.bind(q+4,ident&0xffffffff)
        m.call(22293,PART,k,stubs=m.stubs_for(4411,4662,4666))
        extra = mode==2 and k==197
        expected = {1:(4666,ident),2:(4662,ident),4:(4411,ACT)}
        calls = [expected[mode]] if ident!=-1 and mode in expected else []
        if extra and calls:
            calls.append((4662,240))
        require([(pc,b) for pc,a,b,c,d in m.events]==[(r[i],v) for i,v in calls],"Sound route and stop")
    for k,group,answer,stored in product((197,222,237,238),(0,254,255),(0,MARK),(0,1)):
        allow = m.seed(k)
        byte(m,PART+0xf3,stored)
        m.put(PART+0x278,f32(13,14,15,0))
        byte(m,PART+0x274,23)
        m.put(PART+0x29c,u32(TGT if stored else 0))
        q = table(m,22294,0x380)+8*k
        m.bind(q,group+8*256)
        m.bind(q+4,12)
        m.bind(table(m,22294,0x578)+4*k,bf(1.5))
        m.call(22294,PART,allow=allow,stubs={r[21441]:const(answer),r[22248]:zero})
        ok = group!=255
        require(len(m.events_of(21441))==int(ok) and m.word(PART+0x29c)==(answer if ok else TGT*stored)
                and [x[0] for x in m.events_of(22248)]==([answer] if ok and answer else [TGT]*int(not ok and stored)),"Effect handle and absent group")
        if ok:
            man,p,_,_ = m.events_of(21441)[0]
            require(man==MAN and m.get(p+6,4)==h16(group)+h16(8) and m.get(p+12,8)==words(256,12)
                    and m.word(p+24)==23 and m.get(p+40,16)==f32(1,3,5,0)
                    and m.get(p+56,16)==(f32(13,14,15,0) if stored else f32(0,0,0,0))
                    and m.get(p+72,16)==f32(1.5,1.5,1.5,0),"Effect inputs")

def children(m):
    r = m.r
    for k,ptr in product((222,223,228,237,238),(0,VECTOR)):
        m.put(REQ,words(ACT,(k<<8)+0x50000,VECTOR,MAT,0x12ff0706,3,bf(2),ptr,13,31,41))
        m.call(22296,PART,REQ,allow=m.reset(),stubs=m.construct)
        require(m.word(PART)==r["burst"] and m.get(PART+0xf2,3)==bytes([5,int(bool(ptr)),5])
                and m.get(PART+0xfd,1)==bytes([k]) and m.get(PART+0x26c,4)==words(0x12ff0007)
                and m.word(PART+0x2a8)==(3 if k<=228 else 0)
                and m.get(PART+0x290,12)==words(bf(2),31,41),"Type three initialization")
        def request(cpu,a,b,c,d):
            require((a,b)==(MAN,3) and cpu.get(c,7)==words(ACT)+bytes([2,k,5])
                    and cpu.get(c+8,36)==words(VECTOR,MAT,0x12ff0706,3,bf(2),ptr,13,31,41),
                    "Child request layout")
            return MARK
        m.singles(2)
        ret = m.call(12880,MAN,ACT,2,k,stack=(VECTOR,MAT,6,0x12ff,3,7,5,ptr,13,31,41),
                     stubs={r[12873]:request})
        require(ret==MARK,"Child request result")
        ret = m.call(12946,MAN,ACT,k,VECTOR,stack=(6,3),stubs=m.build,allow=m.reset())
        require(ret==PART and m.word(PART)==r["burst"] and m.word(PART+0x134)==ACT and
                m.get(PART+0xfd,2)==bytes([k,3]) and m.word(PART+0x26c)==0xffff00ff and
                m.get(PART+256,16)==f32(1,3,5,0) and m.word(PART+0x290)==bf(1)
                and m.events_of(22298)[0][0]==696,"Child factory path")
    for k,who in product((23,47,48,49,50,67,74,123,222,223,237,238),range(4)):
        m.seed(k)
        byte(m,PART+0x138,who)
        routes = {23:60,47:52,48:53,49:54,50:55,67:53,74:53,123:52}
        m.call(22289,PART,stubs=m.stubs_for(12946,12944,12945,12880))
        expect = [(r[(12946,12944,12945,12880)[who]],MAN,ACT,routes[k])] if k in routes else []
        require([(pc,a,b,d if who==3 else c) for pc,a,b,c,d in m.events]==expect,"Secondary request filter")

def impact(m):
    r = m.r
    for k,gate,who,ref in product((222,223,224,225,237,238),(0,0x100000,0x200000,0x400000),(0,1),(65535,3)):
        allow = m.seed(k)
        m.put(PART+0x19c,h16(123))
        m.put(PART+0x26e,h16(ref))
        m.put(PART+0x2a0,words(7,8))
        m.put(PART+0x2ac,h16(17)+h16(21)+bytes([33,35]))
        byte(m,PART+0x138,who)
        m.put(ARM+0x1f8,u32(gate))
        m.bind(table(m,22290,0x3b4)+k*2,0x320e)
        m.call(22290,PART,stubs=m.impact,allow=allow)
        scaled = k not in (222,237)
        magnitude = 17*(10 if k==238 else 3)
        require(m.get(PART+0x19c,2)==h16(123 if ref==65535 else ref)
                and m.word(PART+0x1ac)==8*int(scaled)+int(bool(gate&0x300000 and not who))
                and m.get(PART+0x1b0,2)==h16(magnitude if scaled else 0)
                and m.get(PART+0x1a0,2)==h16(0 if scaled else 21)
                and m.get(PART+0x1b6,1)==bytes([0 if scaled else 33])
                and m.get(PART+0x1b9,1)==bytes([0 if scaled else 35]),"Separate child fields and actor options")
        require([e[0] for e in m.events]==[r[17052],r[22959 if scaled else 22961]]+
                [r[19558]]*int(k<=225)+[r[22294],r[22293]],"Child service sequence")
    m.put(ARM+0x1f8,u32(0))
    for k,refuse in product((27,28),(0,1)):
        stubs = {**m.build,r[22495 if k==27 else 22504]:const(0 if refuse else PART)}
        idx = 12903 if k==27 else 12904
        stack = (VECTOR,) if k==27 else (9,VECTOR)
        ret = m.call(idx,MAN,ACT,4,TGT,stack=stack,stubs=stubs,allow=m.reset())
        require(ret==(0 if refuse else PART) and len(m.events_of(12557))==1-refuse
                and m.events[0][1]==(672 if k==27 else 704),"Factory allocation or refusal")
        if not refuse:
            require(m.word(PART)==r["short" if k==27 else "phial"] and
                    m.get(PART+0xfd,2)==bytes([4,k]),"Distinct constructors")
        else:
            require(not m.writes,"Refused constructor writes")

def linked(m):
    r = m.r
    for k,n,limit,path in product((4,5),(1,2),(1,2,3),range(4)):
        g = table(m,22496,0x3c4)
        for j in range(4):
            m.bind(g+4*j,0)
        m.bind(table(m,22496,0x718)+2*k,0x0302)
        p = table(m,22496,0x3b0 if k==4 else 0x3ac)
        for j,val in enumerate((bf(limit),bf(3),bf(5),0,bf(2))):
            m.bind(p+4*j,val)
        allow = m.seed(k)
        byte(m,ARM+0x9a8,path>0)
        m.put(PART,u32(r["phial"]))
        m.put(PART+20,f32(2))
        m.put(PART+0x294,bytes([1,n]))
        m.put(MORE,bytes(696))
        def project(cpu,a,b,c,d):
            cpu.uc.mem_write(cpu.stack(1),f32(91))
            return int(path==3)
        hooks = {**m.build,**m.emit,r[13492]:const(int(path>=2)),r[13478]:project,r[22298]:const(MORE),
                 **m.stubs_for(22959,22961)}
        del hooks[r[12946]]
        m.call("phial_start",PART,stubs=hooks,allow=allow+((MORE,696),))
        hit = limit<=2
        require(r[22497] in m.trace and r[22496] in m.trace and
                all((r[i] in m.trace)==hit for i in (12946,12880,12873,22296,22289))
                and len(m.events_of(13492))==int(hit and path>0) and
                len(m.events_of(13478))==int(hit and path>1)
                and m.get(PART+0x26e,1)==bytes([n-int(hit)]),"Full nested branch and equality")
        if hit:
            require(m.word(MORE)==r["burst"] and m.get(MORE+0xfd,2)==bytes([242-k,3])
                    and m.get(MORE+256,16)==f32(4,91 if path==3 else 3,10,0)
                    and m.word(MORE+0x134)==ACT,"Observed child placement after the factory")
        else:
            require(not any(m.get(MORE,696)),"Below the threshold")
    require(m.summary.pop("phial_start")==48,"Linked case count")
    byte(m,ARM+0x9a8,0)


def survey(images):
    return measure(images,lookup,STARTS,Burst,(send,shorter,longer,attached,starter,sequence,
                                              audiovisual,children,impact,linked))
