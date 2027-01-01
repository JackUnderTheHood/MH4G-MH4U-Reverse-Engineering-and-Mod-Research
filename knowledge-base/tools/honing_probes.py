"""Bounded checks for honing, equipment preview and the Life transition.
Uses isolated synthetic records and a blank manager page per build.
"""

from itertools import product
import struct

from actor_probes import load_word
from apparel_probes import Wardrobe, lookup as apparel, record, BODY, PLAYER, MAN, BANK, MAT, ITEM, OWNER, ROW, OUT, MODEL, OTHER, MASK
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32, h16
from stock_flow import REGIONS

DEF = ARENA+0x90000
PANEL = ARENA+0xa0000
MENU = ARENA+0xb0000
GLOBAL = ARENA+0xd0000
ACTIVE = BODY+0x1c0
PENDING = BODY+0x1dc
STARTS = (424,3557,3922,3923,4209,4228,4230,4272,4286,4297,4355,10973,10987,12856,17399,19300,21992)


def lookup(images):
    found = apparel(images)
    sizes = {424:0x74,3557:0x3c,3922:0x38,4209:0x54,4230:0x98,4272:0x144,4286:0xe8,
             4297:0xcc,4355:0x78,10973:0x88,10987:0x54,12856:0xb4,17399:0x1c8,19300:0x60}
    more = recover(images,{**{i:(0,n) for i,n in sizes.items()},21199:(0x1f78,0x5c),4228:(0x70,0x98)})
    for reg,r in found.items():
        r.update(more[reg])
        im = images[reg]
        targets(im,r,((21199,0x1fd0,3557),(3922,0x18,4501),(3922,0x28,4211),(4211,0x40,4265),
                      (4209,0x10,4239),(4209,0x30,4288),(4228,0x70,4258),(4228,0x88,4272),
                      (4228,0xa0,4235),(4228,0xb4,4265),(4228,0xc8,4230),
                      (4228,0x164,4209),(4228,0x1e4,4258),(4228,0x1fc,4286),
                      (4228,0x680,4297),(4230,0x28,4265),(4272,0xc,4258),(4286,0xc,4258),
                      (4297,0xc,4258),(4355,0x1c,4239),(12856,0x2c,4501),(12856,0x50,4355),
                      (12856,0x80,3922),(12856,0x94,4332),(12856,0xa0,3923),
                      (17399,0x68,21375),(17399,0x9c,424),(17399,0xac,21992),(17399,0x140,19290),
                      (17399,0x18c,19264),(17399,0x1ac,12844),(17399,0x1e8,19318),(17399,0x200,4235),
                      (17399,0x21c,4234),(17399,0x2b0,19322),(17399,0x360,19300),(17399,0x374,19300),
                      (17399,0x3d0,12854),(17399,0x3dc,12848),(17399,0x3e8,19273),
                      (17399,0x3fc,19294),(17399,0x414,17616),(17399,0x424,10973),
                      (17399,0x430,10985),(17399,0x43c,10977),(10973,0x20,10626),
                      (10973,0x3c,10625),(10973,0x54,10630),(10973,0x68,10632),(10973,0x70,10974),
                      (10987,0x20,18921),(10987,0x2c,18948),(10987,0x38,18942)))
        targets(im,r,tuple((21992,o,4501) for o in range(0x20,0x81,16)))
        require(load_word(im,r[4272]+0x144)==load_word(im,r[4286]+0xec)==load_word(im,r[4297]+0xcc),
                "Relic row bank")
        for i in (3922,12856,17399):
            require(load_word(im,r[i]+{3922:0x3c,12856:0xb4,17399:0x470}[i])==r["items"],"Equipment manager")
        for i,o in enumerate((0x14c,)+(0x298,)*5+(0x6c,)+(0x104,)*5+(0x120,)*3+(0x470,0x560,0x138,0x664)):
            require(load_word(im,r[4228]+0x20+4*i)==r[4228]+o,"Stat dispatch")
        r["work"] = load_word(im,r[17399]+0x454)
        r["preview"] = load_word(im,r[17399]+0x464)
        require(r["preview"]==r["work"]+0x7e0 and load_word(im,r[17399]+0x468)==r["active"],
                "Preview owner")
        r["model_key"] = tail(im,r[3922]+0x38)
    return found

class Honing(Wardrobe):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        page = r["work"]&~4095
        require(page==r["preview"]&~4095 and page==(r["active"]+0xa68)&~4095,
                "Unexpected work page")
        self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.bind(r["preview"],PLAYER)
        for offset,target in ((0x448,GLOBAL),(0x458,OWNER),(0x45c,MAN)):
            self.bind(self.word(r[17399]+offset),target)
        for k in range(7,21):
            table = self.word(r[4265]+(0xf0 if k in OTHER else 0xec))
            self.bind(table+4*(k-7),DEF)

    def weapon(self,k,kind=2,mode=0,relic=False,mod=0,opt=0,level=0,extra=0):
        stride = 40 if k in OTHER else 24
        base = DEF+kind*stride
        self.put(base,bytes(stride))
        self.put(base,h16(150+k))
        self.put(base+(12 if k in OTHER else 8),h16(243)+bytes([18,235]))
        if k in OTHER:
            self.put(base+17,[235])
        self.put(base+(28 if k in OTHER else 22),[128 if relic else 0])
        self.put(ITEM,record(k,kind,mode=(mode<<14)|0x2391))
        self.put(ITEM+1,[opt])
        self.put(ITEM+12,h16(level<<8)+h16((extra<<8)|mod))


def transfers(m):
    for n in (*range(69),127,128,400):
        data = (bytes(range(256))*2)[:n]
        m.put(ITEM,data)
        m.put(MAT,bytes([0xcd])*(n+1))
        m.call(424,MAT,ITEM,n,allow=((MAT,n),))
        require(m.get(MAT,n+1)==data+b"\xcd","Copy remainder")
    delta = 0x5c if m.west else 0x58
    for final in (0,6,10):
        src = b"".join(record(k,k*3) for k in (8,1,2,3,4,5,final))
        m.put(OWNER+delta+64,src)
        m.put(MODEL,bytes(256))
        require(m.call(21992,OWNER,MODEL,allow=((MODEL+50,196),))==1 and
                m.get(MODEL+50,196)==src[:168]+bytes([final or 6])+src[169:],"Preview staging")
    require(m.call(21992,(-delta)&MASK,MODEL)==0,"Null character block")
    for i,same in product(range(7),(True,False)):
        m.put(BODY+0x1f8+4*i,u32(77 if same else 10))
        m.put(BODY+0x214+4*i,u32(85))
        m.put(BODY+0x232,h16(0xffff if same else 0x4400))
        m.call(19300,PLAYER,i,77,allow=((BODY+0x232,2),(BODY+0x214+i*4,4)))
        require(m.word(BODY+0x214+4*i)==(85 if same else 77) and
                m.get(BODY+0x232,2)==h16((0xffff^(1<<i)) if same else 0x4400|(1<<i)),
                "Pending slot")
    for k,bit in product(range(23),(0,8)):
        m.put(ITEM,[k,bit])
        val = (5 if k==11 else 15) if bit and k in (11,12) else (
              (0,1,2,3,6,4,7,8,9,10,11,12,13,14)[k-7] if 7<=k<=20 else 0)
        require(m.call(4355,MAN,ITEM)==val,"Weapon class byte")
    for k,state in product(range(1,7),(0,32,64,128,192)):
        m.put(ITEM,record(k))
        m.put(ROW+86,[state])
        require(m.call(4209,MAN,ITEM)==bool(k<6 and state&64),"Narrow armor flag")
    m.put(ITEM,u32(0x217ce843))
    for i in (0,1):
        obj = MODEL+i*0x10f8
        m.call(3923,obj,ITEM,allow=((obj+0x10f0,4),))
        require(m.word(obj+0x10f0)==0x217ce843,"Model color copy")
    for k,mode in product(range(7,21),range(4)):
        m.weapon(k,mode=mode)
        m.call(3922,MODEL,ITEM,allow=((MODEL+0x10d4,28),(MODEL+0x1094,2)))
        require(m.get(MODEL+0x10d4,28)==m.get(ITEM,28) and m.get(MODEL+0x1094,2)==h16(150+k)
                and m.r["model_key"] in m.trace,"Model record copy")
        for request in (0,1,2):
            m.put(PENDING,m.get(ITEM,28))
            m.put(BODY+0x234,h16(request))
            m.put(ACTIVE,bytes(28))
            m.put(BODY+0x31,[255])
            allowed = [(ACTIVE,28),(BODY+0x234,2),(BODY+0x31,1)]
            objs = [BODY+0x5bf8+i*0x10f8 for i in range(2)]
            for obj in objs:
                m.put(obj+0x10d4,bytes(32))
                allowed.extend(((obj+0x10d4,32),(obj+0x1094,2)))
            m.call(12856,MAN,PLAYER,allow=allowed if request else ())
            require(m.get(BODY+0x234,2)==h16(0) and
                    m.trace.count(m.r[3922])==2*bool(request) and m.trace.count(m.r[3923])==2*bool(request),
                    "Weapon handoff")
            if request:
                require(m.get(ACTIVE,28)==m.get(ITEM,28) and
                        all(m.get(obj+0x10d4,28)==m.get(ITEM,28) and
                            m.get(obj+0x1094,2)==h16(150+k) for obj in objs) and
                        all(m.word(obj+0x10e4)>>30==mode for obj in objs),"Both mirrors")

def stat_paths(m):
    for k,opt in product(range(7,21),(0,32)):
        m.weapon(k,opt=opt)
        base = 243+(243//(15 if k==11 else 10) if opt and k in (11,12) else 0)
        require(m.call(4230,MAN,ITEM)==(base if k in OTHER else 0),"Alternate weapon value")
        for mode in range(4):
            m.weapon(k,mode=mode,opt=opt)
            for selector,expected in ((0,18+60*(mode==2)),(6,base+20*(mode==1)),(18,MASK-20),(19,0)):
                require(m.call(4228,MAN,ITEM,selector)==expected,"Non-relic stat branch")
    table = m.word(m.r[4272]+0x144)
    for k,extra,mode,opt in product(range(7,21),range(6),range(4),(0,32)):
        level = (k+extra)%4
        mod = (extra+2*k)%4
        m.weapon(k,mode=mode,relic=True,level=level,mod=mod,opt=opt,extra=extra)
        a,b,c,d = struct.unpack("<hhhh",m.get(table+12*(4*level+mod),8))
        hit = b if k in OTHER else a
        if k in (7,9):
            hit += (0,10,20,0,0,0)[extra]
        if k in (11,12) and opt:
            hit += int(hit/(15 if k==11 else 10))
        defense = c+((0,10,20,20,35,0)[extra] if k in (8,10) else 0)
        other = d+((0,10,20,0,0,0)[extra] if k in (13,17) else 0)
        for idx,selector,expected in ((4272,6,hit),(4286,0,defense),(4297,18,other)):
            require(m.call(idx,MAN,ITEM)==expected&MASK,"Relic stat row")
            adjust = 20 if idx==4272 and mode==1 else 0
            require(m.call(4228,MAN,ITEM,selector)==(expected+adjust)&MASK and
                    m.r[idx] in m.trace,"Relic stat dispatch")

def preview(m):
    def restore(cpu,actor,source,*_):
        require(actor==PLAYER and source==m.r["work"]+0x640,"Preview reload")
        m.put(ACTIVE,replacement)

    r = m.r
    stubs = {r[i]:(lambda *_:0) for i in (21375,19264,12844,12854,12848,19273,19294,17616,
                                         10973,10977,10985,19318)}
    stubs[r[19290]] = restore
    m.put(BODY+0x93e8,[1])
    for k,new,id_change,old,now in product((7,11,20),(0,1),(0,1),range(4),range(4)):
        target = k if not new else 12
        m.put(ITEM,record(target))
        m.put(ACTIVE,record(k,mode=0x12a9|(old<<14)))
        replacement = record(target,2+id_change,mode=0x2493|(now<<14))
        previous = old if not (new or id_change) else now
        expected = record(target,2+id_change,mode=0x2493|(previous<<14))
        panel = MENU+0xb708
        allowed = ((r["work"]+0x640,400),(r["preview"],4),(GLOBAL+0xba0,8),(MAN+0x6c,1),
                   (BANK+0x1c,4),(PLAYER+0xd2c,1),(BODY+0x10,12),(BODY+0x20,20),(ACTIVE+18,2),
                   (PENDING,28),(BODY+0x232,4),(BODY+0x228,8),(panel+0x25c,4))
        m.call(17399,MENU,ITEM,1,stubs=stubs,allow=allowed)
        require(m.get(ACTIVE,28)==m.get(PENDING,28)==expected and
                (r[17399]+0x29c in m.trace)==(old!=now and not (new or id_change)) and
                m.get(BODY+0x234,2)==h16(1) and m.word(panel+0x25c)==PLAYER and
                r[19322] in m.trace and r[10973] in m.trace,"Preview identity and selector")
    controls = (10626,10625,10630,10632,10974)
    handles = (18921,18948,18942)
    dispatch = {r[i]:(lambda *_:0) for i in controls+handles}
    for enabled in (0,1,2):
        m.put(PANEL+0x50,[enabled])
        m.put(PANEL+0xe8,u32(0xfafa))
        m.call(10973,PANEL,stubs=dispatch,allow=((PANEL+0x50,1),(PANEL+0xe8,4)) if not enabled else ())
        require([e[0] for e in m.events]==([] if enabled else [r[i] for i in controls]) and
                m.get(PANEL+0x50,1)==bytes([enabled or 1]) and m.word(PANEL+0xe8)==(0xfafa if enabled else 0),
                "Panel initialization")
        m.put(PANEL+0x50,[enabled])
        m.put(PANEL,struct.pack("<4I",11,12,13,14))
        m.call(10987,PANEL,stubs=dispatch,allow=((PANEL+0x50,1),) if enabled else ())
        require([e[:2] for e in m.events]==([(r[i],j) for j in range(11,15) for i in handles] if enabled else [])
                and m.get(PANEL+0x50,1)==bytes(1),"Panel release")

def transition(m):
    # Preserve every returned halfword. The caller owns the event seed.
    values = []
    for seed in range(65536):
        raw = 176*(seed or 1)
        value = m.call(3557,MAN,seed)
        require(value==(raw+173*(raw//65363))&65535,"Life transition")
        values.append(value)
    accepted = sum(v%100<30 for v in values)
    visited = set()
    cycles = 0
    for seed in range(65536):
        if seed in visited:
            continue
        track = set()
        while seed not in track and seed not in visited:
            track.add(seed)
            seed = values[seed]
        cycles += int(seed in track)
        visited.update(track)
    require(accepted==19674 and cycles==17,"Life finite input domain")


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Honing(images[reg],reg,r)
        for test in (transfers,preview,stat_paths,transition):
            test(m)
        require(set(m.summary)==set(STARTS) and min(m.summary.values())>=2,"Honing coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Honing case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in STARTS}
