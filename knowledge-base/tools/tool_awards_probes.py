"""Selected-item panel changes and six tool counters feeding the stock item debit."""
from itertools import product
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,const,zero
from replay_native import ARENA,u32,h16
from weapon_hud_probes import ACT,BODY,WORK,TABLE,TRIGGER,byte,word,mask
import inventory_probes as bag

STARTS = (3541,4503,19364,19645,19890,20185,21799)
ROWS = BODY+0x236
DRAWS = ARENA+0x100000


def lookup(images):
    rows = recover(images,{20185:(0,256),19645:(0,36),19364:(0,368)})
    extra = bag.lookup(images)
    for reg,r in rows.items():
        im = images[reg]
        targets(im,r,[(19645,x,k)for x,k in (
                (0xf0,24318),(0x104,19890),(0x118,24318),(0x12c,19890),(0x13c,19890),(0x148,4503),
                (0x160,24318),(0x174,19890),(0x18c,24318),(0x1a0,19890),(0x1b8,24315),(0x1cc,19890),
                (0x1f4,19330),(0x20c,19908))])
        targets(im,r,[(19364,x,k) for x,k in (
                (0x38,13976),(0x44,19645),(0x50,24318),(0xa8,24318),(0xc0,24318),(0xd8,24318),
                (0xf8,24318),(0x108,19890),(0x158,20169),(0x1b4,11716),(0x1d4,3541),
                (0x218,19330),(0x29c,19330))])
        targets(im,r,[(3541,0x3c,19092),(3541,0x5c,19092),(3541,0xa4,21799),(19092,0x3c,24319)])
        r["audio"] = load_word(im,r[19364]+0x2ac)
        r["best"] = tail(im,r[19364]+0x22c)
        r["tone"] = tail(im,r[19364]+0x258)
        require(r["tone"]==tail(im,r[19364]+0x278)==tail(im,r[19364]+0x28c),"One cue setter")
        r[3637] = tail(im,r[19890]+12)
        r["draw"] = load_word(im,r[19890]+16)
        r["steps"] = load_word(im,r[19645]+0x220)
        require(ACT==bag.PLAYER and WORK==bag.WORK and ROWS==bag.BAG and
                all(extra[reg][i]==r[i] for i in set(extra[reg])&set(r)),"Check shared inventory calls")
        r.update(extra[reg])
        r["order"] = load_word(im,r["best"]+(188 if reg=="jpn" else 184))
        require(r["sys"]==r["draw"],"The item helper and the indexed draw use the same synthetic root")
    return rows

class Tools(Fixture):
    def __init__(self,*args):
        super().__init__(*args)
        self.globals(draw=DRAWS,store=bag.STORE,crew=bag.ROSTER,audio=TABLE,session=bag.SESSION)
        word(self,ACT+0xe30,BODY)
        word(self,ACT+0xa29c,WORK)
        self.save = bag.STORE+(0x58 if self.region=="jpn" else 0x5c)
        self.history = self.save+0xf220
        self.best = bag.SESSION+(0xeaa0 if self.region=="jpn" else 0xf2a8)
        require(self.get(self.r["steps"],3)==bytes([0,1,3]),"Counter threshold order")

def cursors(m):
    for chosen,active,force,visible,counter,height,extent in product(range(2),range(2),(0,32),range(2),
            (0,89,90,98,99,100,188,189,190,255),(0,2,3,4,15,16),(0,16,17,141,150)):
        at = 44 if chosen else 8
        mask(m,WORK+0x584,at)
        mask(m,ROWS+4*44,0x790)
        mask(m,ROWS+4*8,0x78f)
        mask(m,WORK+0x586,0x78f+int(not chosen))
        m.put(WORK+0x588,bytes([active,force]))
        phase = (0,1,9,10,11,255)[(height+counter+visible)%6]
        m.put(TABLE,bytes([visible,phase,counter,height]))
        m.put(TRIGGER,bytes([0x52,extent,0x16]))
        m.call(20185,ACT,TABLE,TRIGGER,allow=((TABLE,4),(TRIGGER+1,1)))
        if active:
            k = (counter+1)&255
            step = 100 if force else 40 if 90<=k<100 or k>=190 else k
            level = height+(height<3)-(height>3) if chosen else min(3,max(0,height-1))
            width = min(150,extent+10)
        else:
            step = 0
            if chosen!=visible:
                level = 16*chosen
            else:
                level = min(16,height+1) if chosen else min(3,max(0,height-1))
            width = max(0,extent-16)
        require(m.get(TABLE,4)==bytes([chosen,phase+int(phase<10) if active else max(0,phase-1),step,level])
                and m.get(TRIGGER,3)==bytes([0x52,width,0x16]),"Selected row, clock and independent progress byte")


def arithmetic(m):
    for seed in (0,1,2,12,17,18,25,100,1023,65535):
        m.put(DRAWS+32,h16(2)+h16(seed)+h16(3))
        want = 176*(seed or 1)%65363
        require(m.call(19890,ACT,allow=((DRAWS+34,2),))==want and
                m.get(DRAWS+32,6)==h16(2)+h16(want)+h16(3),"Actor request uses lane one")
    for x,y in product((0,1,3,5,17,128,255,256,511,512,65535,65536,2**30,2**31,2**32-1),
                        (1,2,3,5,8,10,15,22,255,0x8001,0x80000000,0xffffffff)):
        result = m.call(4503,x,y)
        require((result,m.uc.reg_read(m.regs[1]))==divmod(x,y),"Unsigned quotient and remainder")

def settle(m,item,flags,current,seed,count):
    r = m.r
    column = (item-161)%3
    limit = (0,1,3)[column]
    slot = WORK+0x5ac+item-161
    p = ROWS+4*15
    m.put(WORK+0x5ac,bytes([37])*6)
    mask(m,WORK+0x584,15)
    mask(m,WORK+0x586,item)
    if 161<=item<=166:
        byte(m,slot,current)
    m.put(p,h16(item)+h16(count) if count else bytes(4))
    bit = m.history+4*(item>>5)
    word(m,bit,0)
    mask(m,DRAWS+34,seed)
    events = []
    def check(cpu,a,b,c,d):
        require(a==ACT,"Resolve the current actor")
        events.append(b)
        return (flags>>[231,232,230,229,10].index(b))&1
    def notify(cpu,a,b,c,d):
        require((a,b,c,d)==(ACT,2,57,item) and m.get(p,4)==(h16(item)+h16(count) if count else bytes(4)),
                "Message before debit")
    predicted = []
    value = seed
    def roll():
        nonlocal value
        value = 176*(value or 1)%65363
        return value
    reject = False
    next_count = (current+1)&255
    if 161<=item<=166 and next_count>limit:
        next_count = limit+1
        divisor = (3,10,15)[column]
        for j,(code,n) in enumerate(((231,4),(232,2))):
            predicted.append(code)
            if flags&(1<<j) and roll()%n==0:
                divisor = 1+(divisor>>1)
        reject = roll()%divisor!=0
        for j,(code,n) in enumerate(((230,4),(229,2),(10,4)),2):
            if reject:
                break
            predicted.append(code)
            reject = bool(flags&(1<<j) and roll()%n==0)
        if not reject:
            next_count = 0
    else:
        reject = True
    m.call(19645,ACT,stubs={r[24318]:check,r[24315]:check,r[19330]:notify,**m.stubs_for(19443,19555)},
           allow=((WORK+0x5ac,6),(DRAWS+34,2),(p,4),(bit,4)))
    require(m.get(DRAWS+34,2)==h16(value) and events==predicted,"Ordered option checks and random state")
    require(m.get(WORK+0x5ac,6)==bytes(next_count if item==k else 37 for k in range(161,167)),
            "Six independent bounded counters")
    require(m.trace.count(r[19908])==len(m.events_of(19330))==int(not reject),"Break and item debit")
    remaining = count-int(not reject)
    require(m.get(p,4)==(h16(item)+h16(remaining) if remaining>0 else bytes(4)),"Final inventory row")

def tools(m):
    for item,n,count,seed in product(range(160,168),(0,1,2,3,4,250,255),(0,1,3),(0,15)):
        settle(m,item,0,n,seed,count)
    for item,flags,seed in product(range(161,167),range(32),(1,2,3,6,7,15,61,411,531,963,1808,6295,65535)):
        settle(m,item,flags,4,seed,2)

def counts(m):
    for slot in (m.save,m.save+0x100,m.save+0x200):
        require(m.call(21799,bag.STORE,slot)==slot+0xcaf4,"Saved bag prefix")
    word(m,bag.ROSTER+0xaa8,1)
    word(m,bag.ROSTER+0xa98,ACT)
    for source,local,pos,amount in product((0,1,2,5),range(2),(0,8,31,32,39,40),(-3,0,2,32767)):
        m.put(ROWS,bytes(184))
        m.put(m.save+0xcaf4,bytes(184))
        byte(m,DRAWS+43,source)
        for base,n in ((ROWS,amount),(m.save+0xcaf4,amount-2)):
            m.put(base+4*pos,h16(0x331)+h16(n&65535))
            m.put(base+4*(pos+1),h16(0x331)+h16(7))
        m.put(DRAWS+90,bytes(1))
        out = m.call(3541,DRAWS,ACT,0x331,stubs={m.r[24319]:const(local)})
        expected = (amount-2 if pos<32 else 0) if source==2 else amount if local and pos<40 else 0
        require(out==expected&0xffffffff,"First matching signed quantity in the chosen bank")
    for player,item in ((0,1),(ACT,0),(ACT,0x791)):
        require(m.call(3541,DRAWS,player,item)==0 and m.r[21799] not in m.trace and m.r[19092] not in m.trace,
                "Reject before asking the actor or save manager")

def award(m):
    r = m.r
    mask(m,WORK+0x590,0x123)
    byte(m,DRAWS+43,1)
    word(m,bag.ROSTER+0xaa8,1)
    word(m,bag.ROSTER+0xa98,ACT)
    ids = (0,8,176,36,37,38,39,0x670,0x671,0x331,758)
    for item,kind,blocked,code in product(ids,(1,2,3,8,9),range(2),range(7)):
        byte(m,TABLE+157,0)
        byte(m,BODY+7,0)
        m.put(ROWS,bytes(184))
        m.put(ROWS+8,h16(0x331)+h16(1))
        calls = []
        def grant(cpu,a,b,c,d):
            require((a,b,c,d,cpu.stack(),cpu.stack(1))==(ACT,item,0x123,3,2,0),"Award arguments")
            calls.append(1)
            return code
        m.call(19364,ACT,kind,item,2,stubs={r[13976]:const(blocked),r[20169]:grant,r[24319]:const(1),
                 **m.stubs_for(24318,19645,19330,19890)},allow=((TABLE+157,1),(BODY+7,1),(m.best,4)))
        check = item!=0 and kind in (2,3,8)
        carried = item==0x331 and code<3
        cue = 1 if not item or code in (3,5) else 5 if carried else 4 if item==758 else 2
        require(len(calls)==int(item!=0) and len(m.events_of(19645))==int(check and not blocked)
                and len(m.events_of(13976))==int(check),"Three tool categories and a veto")
        require(m.get(TABLE+157,1)==bytes([cue]) and m.get(BODY+7,1)==bytes([carried])
                and m.events_of(19330)==([(ACT,2,60,item)] if carried else [] if item else [(ACT,0,13,0)]),
                "Empty, carried and other award cues")

    for item,flags,x in product((35,36,37,38,39,40,176,0x66f,0x670,0x671,0x672),
                                (0,1,2,4,8,16,18,31),(0,19,20,29,30,49,50,99,100,119,149)):
        def option(cpu,a,b,c,d):
            return (flags>>(241,41,42,15,43).index(b))&1
        result = []
        def quantity(cpu,*args):
            result.append(cpu.stack())
            return 3
        m.call(19364,ACT,1,item,255,stubs={r[20169]:quantity,r[24318]:option,r[19890]:const(x)},
               allow=((TABLE+157,1),))
        chance = 50 if flags&2 else 30 if flags&12 else 20 if flags&16 else 0
        special = item in (36,37,38,39,0x670,0x671)
        inc = bool(flags&1) if item==176 else special and x%100<chance
        require(result==[0 if inc else 255] and len(m.events_of(19890))==int(special),
                "Key priority, strict threshold and byte quantity wrap")

def order(m):
    r = m.r
    require(m.get(r["order"],6)==h16(0x1ee)+h16(0x1fc)+h16(0x214),"First three priority entries")
    for session,initial,new,code in product((0,1,2,5),(0,0x1ee,0x1fc,0x214),(8,0x1ee,0x1fc,0x214),(0,1,2,4)):
        byte(m,DRAWS+43,session)
        word(m,m.best,initial)
        m.call(19364,ACT,1,new,2,stubs={r[20169]:const(code),r[24318]:zero},
               allow=((TABLE+157,1),(m.best,4)))
        def rank(i):
            return (0x1ee,0x1fc,0x214,8).index(i or 8)
        update = session in (1,5) and code<3 and rank(new)<rank(initial)
        require(m.word(m.best)==(new if update else initial) and (r["best"] in m.trace)==(code<3),
                "Earlier listed award in two selected modes")


def linked(m):
    r = m.r
    item = 0xa1
    p = ROWS+60
    mask(m,WORK+0x584,15)
    mask(m,WORK+0x586,item)
    for kind,blocked,seed in product(range(10),range(2),(1,15)):
        m.put(ROWS,bytes(184))
        m.put(p,h16(item)+h16(1))
        byte(m,WORK+0x5ac,0)
        byte(m,DRAWS+43,1)
        mask(m,DRAWS+34,seed)
        def grant(cpu,*args):
            require(m.get(p,4)==(bytes(4) if consume else h16(item)+h16(1)),"Check the tool before granting")
            return 3
        use = kind in (2,3,8) and not blocked
        consume = use and seed==15
        m.call(19364,ACT,kind,8,1,stubs={r[13976]:const(blocked),r[20169]:grant,
               **m.stubs_for(24318,24315,19330,19443,19555)},
               allow=((p,4),(WORK+0x5ac,1),(DRAWS+34,2),(TABLE+157,1),(m.history+20,4)))
        require(m.trace.count(r[19645])==int(use) and m.trace.count(r[19908])==int(consume)
                and len(m.events_of(20169))==1,"Category gate, tool loss and attempted grant")


def survey(images):
    return measure(images,lookup,STARTS,Tools,(cursors,arithmetic,tools,counts,award,order,linked))
