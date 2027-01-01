"""Measure native texture reader choices and synthetic memory placement."""
from itertools import product

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require, records
from region_fixture import zero, const, measure
from replay_native import u32, h16
from textures_probes import (Texture, lookup as base_lookup, words, OWNER, STATE, PEER, DATA, CHILD,
                             PARAM, SYS, VT, SPEC, QUEST, OUT, ROSTER, HUNT, SERVICE)
from layout_members import HERE

STARTS = (20715,12388,12392,12395,12297,12298,12299,12300,12334)


def lookup(images):
    rows = base_lookup(images)
    other = recover(images,{20715:(0x100,0x400)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(other[reg])
        r["reader"] = r[20715]+0x100
        table = [v for v in records(HERE/"dispatch.tsv") if v["region"]==reg and v["class_name"]=="rTexture"]
        require(len(table)==1 and int(table[0]["read"],16)==r["reader"] and
                load_word(im,int(table[0]["vtable"],16)+44)==r["reader"],"Known indirect reader")
        require(tail(im,r[20715]+12)==r[12382]+0x90,"Dispatch to the residency block")
        targets(im,r,((20715,0x118,2850),(20715,0x12c,2839),(20715,0x158,2851),(20715,0x360,12388),
                      (20715,0x62c,12403),(20715,0x670,12400),(20715,0x680,12392),(20715,0x69c,2840),
                      (20715,0x6ac,2839),(20715,0x6b8,12395),(20715,0x768,12392),(20715,0x784,12395)))
        targets(im,r,((12382,0xd8,12299),(12382,0x124,12297),(12382,0x13c,12380),(12382,0x148,12441),
                      (12382,0x158,21248),(12382,0x168,12433),(12382,0x1bc,12387),(12382,0x1dc,12300),
                      (12382,0x214,12390),(12392,0x34,12380),(12392,0x74,12297),(12395,0x24,12441),
                      (12395,0x34,21248),(12395,0x44,12433),(12395,0x68,12300),
                      (12298,0x40,12334),(12299,0x90,12334)))
    return rows

class Upload(Texture):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.put(PARAM+4,words(SYS,SYS+128,SYS+256,SYS+384))
        self.put(VT+40,u32(SERVICE+20))
        self.put(VT+256+68,u32(SERVICE+24))
        self.put(ROSTER,u32(VT+256))
        self.common = {**self.stores,SERVICE+20:const(DATA+0x4000)}
        self.header = load_word(im,r[12434]+28)

    def reader(self,buf,drop=None,empty=False):
        self.pos = 0
        self.spans = []
        self.skip = []
        def take(cpu,ctx,target,n,last):
            self.spans.append((target,n))
            if target!=DATA:
                require(self.pos+n<=len(buf),"Short texture metadata")
                self.put(target,buf[self.pos:self.pos+n])
            self.pos += n
            return n
        def advance(cpu,ctx,n,*rest):
            self.skip.append(n)
            self.pos += n
            return n
        self.put(OUT,bytes(240))
        self.put(CHILD,bytes(140))
        self.put(PEER+0xa083,bytes(2))
        self.bind(self.r["published"],ROSTER if drop is not None else 0)
        stubs = {**self.common,**self.stubs_for(2850,2851),self.r[2839]:take,self.r[2840]:advance,
                 SERVICE+24:const(0 if drop is None else drop-2)}
        if empty:
            stubs[SERVICE+4] = zero
        self.writes.clear()
        result = self.run("read",self.r["reader"],OUT,SPEC,stubs=stubs)
        require(all(OUT<=p<=OUT+240-n or CHILD<=p<=CHILD+140-n for p,n in self.writes),
                "Metadata write escaped the instance and child")
        return result

def pools(m):
    for value in (0,77,255):
        m.put(OUT,bytes([value])*20)
        m.call(12434,OUT,allow=((OUT,16),))
        require(m.get(OUT,20)==words(m.header,0xffffffff,1,0)+bytes([value])*4,"Shared header")
    require(m.summary.pop(12434)==3,"Header controls already indexed by registry")
    for n in (0,1,2,3,4,8,63,64,65,1024,4096,8191):
        require(m.call(12388,n)==n.bit_length(),"Count binary places")
    for heap in (SYS+128,SYS+256):
        m.put(heap+0x36,h16(0))
        m.put(heap+0x5c,u32(SPEC))
    m.put(SPEC+16,u32(0x02000000))
    for base,n,size,align,kind in product((DATA,DATA+3,0x0217fff0,0x01fffff0),(7,32,48,65),
                                           (5,16,32,33),(8,16),(1,4,6)):
        m.put(SYS+128+0x54,u32(STATE))
        m.put(STATE,bytes(24))
        m.put(STATE+16,words(base,n))
        x = (base+align-1)&-align
        end = x+((size+3)&-4)
        match = end<=base+n and (kind!=4 or end<=0x02180000) and (kind!=6 or x>>25==end>>25)
        require(m.call(12334,SYS+128,size,align,kind)==match,"Capacity and placement")
    for first,second,requested,flags in product((0,1),(0,1),(0,1,2),(0,1,2,3)):
        m.put(SYS+128+0x54,u32(STATE*first))
        m.put(SYS+256+0x54,u32(STATE*second))
        m.put(STATE+16,words(DATA,256))
        other = 3-requested
        available = (1,first,second)
        chosen = requested if available[requested] else other if available[other] else 255 if flags&1 else 0
        m.put(OUT,bytes([91])*4)
        require(m.call(12299,PARAM,requested,1,128,stack=(16,flags))==chosen,"Pool selection")
        ret = m.call(12298,PARAM,OUT,requested,1,stack=(128,16,412,flags),stubs={SERVICE+20:const(DATA+0x4000)},allow=((OUT,1),))
        require(m.get(OUT,4)==bytes([chosen,91,91,91]),"Placement byte")
        require(ret==(0 if chosen==255 else DATA+0x4000),"Allocation return")
    for kind,flags in product(range(6),(0,2)):
        for loc in (0,1,2):
            values = []
            def allocate(cpu,ctx,n,align,key):
                values.append((ctx,n,align,key,cpu.stack()))
                return DATA
            v = m.call(12297,PARAM,loc,kind,32,stack=(16,7,flags),stubs={SERVICE+20:allocate})
            require(v==DATA and values==[(SYS+128*loc,32,16,7,(1+5*bool(flags) if kind==1 else kind))],
                    "Selected heap and parameters")
            m.call(12300,PARAM,loc,1,DATA,stubs=m.common)
            require(m.events[0][1:3]==(SYS+128*loc,DATA),"Release via selected heap")

def staged(m):
    for loc,n in product((0,1,2,3),(512,1024,1032,2048,3064)):
        m.put(PEER,bytes(140))
        m.put(PEER+17,bytes([loc]))
        m.put(PEER+20,words(n,DATA))
        m.put(OWNER+0x8a84,u32(0))
        blocks = []
        def alloc(cpu,ctx,amount,*args):
            if args[0]==16:
                return QUEST
            p = DATA+0x8000+2048*len(blocks)
            blocks.append((p,amount))
            return p
        stubs = {**m.common,SERVICE+16:alloc}
        dest = m.call(12392,PEER,stubs=stubs,allow=((PEER,140),(CHILD,48),(QUEST,64)))
        staged = loc in (1,2)
        multi = staged and n>1024
        predicted = DATA if not staged else DATA+0x4000 if multi else DATA+0x8000
        require(dest==predicted and m.word(PEER+64)==dest and m.word(PEER+132)==CHILD*staged
                and m.word(PEER+136)==(DATA+0x4000)*multi,"Contiguous write target")
        body = bytes((19*i+i//1024)%256 for i in range(n))
        m.put(dest,body)
        m.call(12395,PEER,stubs=stubs,allow=((PEER,140),(CHILD,48),(OWNER+0x8a84,4),(HUNT,4),*blocks))
        require(m.word(OWNER+0x8a84)==staged and not any(m.word(PEER+p) for p in (64,132,136)),
                "Close and clear")
        require(bool([1 for e in m.events if e[0]==SERVICE+8 and e[2]==dest])==multi,
                "Free only the temporary linear allocation")
        if staged:
            require(m.word(HUNT)==CHILD and m.word(CHILD+8)==1 and
                    b"".join(m.get(p,s) for p,s in blocks)==body,"Queued bytes and final reference")
        else:
            require(not m.events and m.get(DATA,n)==body,"Direct bytes")
    for loc,release,kind,ready in product((0,1,2,3),(0,1),(2,6),(0,1)):
        m.put(OUT+208,u32(PEER))
        m.put(PEER,bytes(140))
        m.put(PEER+17,bytes([loc]))
        m.put(PEER+20,words(384,DATA,0x80008,kind<<28|1<<8|1,6,0x14010001))
        m.put(OWNER+0x8a84,u32(0))
        m.put(STATE+16,words(DATA,512))
        m.put(SYS+128+0x54,u32(ready*STATE))
        m.put(SYS+256+0x54,u32(0))
        prev = bytes((i+16)&255 for i in range(384))
        m.put(DATA,prev)
        changed = not loc and bool(ready)
        ret = m.call(20715,OUT,1,release,stubs=m.common,
                     allow=((PEER,140),(CHILD,48),(OWNER+0x8a84,4),(HUNT,4),(DATA+0x8000,384)))
        require(ret==int(loc in (1,2) or changed) and m.word(OWNER+0x8a84)==changed,"Residency decision")
        if changed:
            require(m.get(DATA+0x8000,384)==prev and m.word(PEER+24)==DATA+0x4000
                    and m.word(PEER+136)==(0 if release else DATA)
                    and m.r[12390 if kind==6 else 12387] in m.trace,"Promotion and retirement")
        else:
            require(not m.events and m.word(PEER+24)==DATA,"No move")

def streams(m):
    for x,y,n in ((64,32,3),(512,256,5),(256,256,4)):
        data = words(0x584554,0x200800a5,x<<6|y<<19|n,1|12<<8|1<<16)
        offsets = [0]
        for j in range(n):
            offsets.append(offsets[-1]+(x>>j)*(y>>j))
        data += words(*offsets[:-1])
        for selected in (0,1,2,3,4,5):
            result = m.reader(data,selected)
            drop = min(selected,n-1,max(0,max(x,y).bit_length()-8))
            require(result==1 and m.skip==[offsets[drop]] and m.pos==len(data)+offsets[-1] and
                    m.word(OUT+232)==drop and m.word(CHILD+28)==(x>>drop)|(y>>drop)<<16
                    and m.spans[-1]==(DATA,offsets[-1]-offsets[drop]),"Selected first level")
        require(not m.reader(data,empty=True) and not m.word(OUT+208)
                and m.pos==len(data),"Refused texture")
        for bad in (0,4):
            damaged = bytearray(data)
            damaged[bad] ^= 1
            require(not m.reader(damaged) and not m.word(OUT+208) and m.pos==16,"Invalid header")
    require(m.summary.pop("read")==27,"Reader calls kept separate from wrapper")


def survey(images):
    return measure(images,lookup,STARTS,Upload,(pools,staged,streams))
