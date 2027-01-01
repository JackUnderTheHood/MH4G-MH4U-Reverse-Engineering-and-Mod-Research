"""Independent cross-sections and route witnesses on decoded terrace files."""
from collections import defaultdict, deque, Counter
from math import atan2, degrees, dist, hypot, ceil
from field_routes import Geometry, obstruction, sample
from field_gates import endpoint
from level_items import table
from steppe_data import parts, sbc_offsets, sbc_geometry, unpack, fetch
from verify_patch import check, seams, h, vec, u
from verify_overlap import model_faces

JUMP_HEIGHT = {7: (8000,9260)}
SKIP = {4:{3},6:{0,4,17},7:{0,17},8:{5}}
# Start each itinerary at the actual SIS arrival, and approach the hub
# without treating either a climb or a jump as a passable slope.
HUBS = {4:(500,-1860),6:(1920,1320),7:(0,0),8:(700,650)}
APPROACH = {
    4:{2:[(-4000,880),(-3040,-80),(-2560,-400),(-2080,-480),(-1600,-880),(-640,-1280),(-160,-1760),(320,-1840)],
       7:[(4960,-4080),(4640,-3760),(4400,-3760),(4240,-3600),(4000,-3600),(3760,-3360),(3280,-3360),(2640,-2720),(2480,-2640),(2160,-2640),(1760,-2240),(1440,-2080),(720,-2080)],
       8:[(2240,2880),(2160,2720),(2000,2560),(2000,480),(1520,0),(1520,-560),(1360,-720),(1360,-800),(640,-1520),(640,-1600),(480,-1760)],
       9:[(0,-2960),(0,-2480),(320,-2000)]},
    6:{5:[(-720,-2400),(-720,1120),(-480,1360),(-400,1360),(-320,1440),(-160,1440),(-80,1360),(1840,1360)],
       8:[(3200,3360),(3200,3280),(2000,2080),(2000,2000),(1920,1920),(2000,1840),(2000,1600),(1920,1520)],
       10:[(2720,880),(2240,960)]},
    7:{4:[(-1600,6160),(-1600,4720),(-1440,4240),(-1280,3280),(-1200,2800),(-1200,1360),(-880,880),(-400,400)],
       8:[(560,-320),(80,-80)],
       5:[(-50,-6490),(45,-5860),(40,-5390)]},
    8:{3:[(-720,2320),(-560,2160),(-560,2080),(-800,1840),(-800,1200),(-720,1120),(-720,960),(-400,640)],
       4:[(-3280,880),(-2320,880),(-1840,720),(-880,720),(-400,640),(560,640)],
       6:[(2880,-160),(2400,-80),(1920,400),(960,400)],
       7:[(-1570,-2650),(-1240,-2400),(-1170,-1840)]}
}
class Chamber:
    def __init__(self,n,raw,items,local=True):
        self.number=n
        self.g,self.w,self.m,self.layers=(Geometry(52) for _ in range(4))
        self.g.add("g00",raw["g00"])
        self.roles={name:[role for _,_,_,_,count,_,_,role in parts(raw[name]) for i in range(count)]
                    for name in ("g00","w00","w00-shell")}
        self.local=local
        for kind in ("w00","w00-shell"):
            self.w.add(kind,raw[kind])
        for kind in ("cam","g00-shell"):
            self.layers.add(kind,raw[kind])
        base=f"m01a{n:02d}d"
        self.exits,self.gates=seams.read_info(raw[base+"-info"])
        for name in [base]+({7:[base+"-light",base+"-nolight"]}.get(n,[])):
            if name not in raw: continue
            # In 06 the first two coincident water passes are separately
            # verified. They should not count as solid rock over the bed.
            skip=0
            if n==6 and name==base:
                d=raw[name]
                for g in range(2):
                    rec=u(d,52)+48*g
                    ids=unpack(d,u(d,60)+2*u(d,rec+24),str(u(d,rec+28))+"H")
                    skip+=sum(len(set(ids[j:j+3]))==3 for j in range(len(ids)-2))
            for i,tri in enumerate(model_faces(raw[name])):
                if i<skip:continue
                lo,hi={4:(-3000,2000),6:(-550,2400),7:(7460,9690),8:(200,3400)}[n]
                if min(t[1] for t in tri)<=hi and max(t[1] for t in tri)>=lo:
                    self.m.insert(name,i,list(tri))
        if n==4 and local:
            for name,shift in [("k00m00",(2000,-600,-1500)),("k01m00",(600,-800,-200))]:
                script=raw.get("m01a04d-"+name[:3])
                if script is not None:shift=unpack(script,1504 if name=="k00m00" else 1472,"3f")
                self.m.add(name,raw[name],shift,model=True)
        self.sites={}
        for filename,d in items.items():
            for (room,label),offset in table(d,filename).items():
                if n==room:self.sites[label]=unpack(d,offset,"5f")
        self.cache={}

    def levels(self,x,z):
        ys=sorted((y for y,_,(i,k) in self.g.heights(x,z)
                   if k not in SKIP[self.number] and (self.local or not self.roles["g00"][i])),reverse=True)
        last=None
        for y in ys:
            if last is None or last-y>=210:yield y
            last=y

    def blocked(self,x,y,z,radius=74):
        for tag,(i,k),t in self.w.nearby(x,z):
            if not self.local and self.roles[tag][i]:continue
            if obstruction(t,x,y,z,radius,220):return tag,i,k

    def visual(self,x,y,z):
        hits=[v-y for v,tag,j in self.m.heights(x,z,True) if y-200<v<y+520]
        return min(map(abs,hits),default=10000),max(hits,default=-10000)

    def probe(self,x,z,radius=74):
        key=(x,z,radius)
        if key not in self.cache:
            self.cache[key]=tuple(y for y in self.levels(x,z) if not self.blocked(x,y,z,radius))
        return self.cache[key]

    def flood(self, step=80,radius=74):
        # Keep distinct seeds. Merging all gates into a single flood
        # cannot by itself establish whether two arrivals are connected.
        components={}
        seeds={}
        for peer,_,p in self.gates:
            x,y,z=p
            a,b=round(x/step)*step,round(z/step)*step
            candidates=[(i,j,k) for i in range(a-step,a+step+1,step) for k in range(b-step,b+step+1,step)
                        for j in self.probe(i,k,radius) if abs(j-y)<155]
            if not candidates:continue
            seed=min(candidates,key=lambda q:dist(p,q))
            seeds[peer]=seed
            if seed in components:continue
            queue=deque([seed]);components[seed]=peer
            while queue:
                x,y,z=queue.popleft()
                for a,b in ((x+step,z),(x-step,z),(x,z+step),(x,z-step)):
                    for t in self.probe(a,b,radius):
                        if abs(y-t)>step*.92 or (a,t,b) in components:continue
                        components[a,t,b]=peer
                        queue.append((a,t,b))
        self.seeds={peer:components[s] for peer,s in seeds.items()}
        return components

    def sites_in_reach(self, step=80,radius=74):
        flood=self.flood(step,radius)
        result={}
        for label,(x,y,z,r,h) in self.sites.items():
            visible=1e6;best=1e6;witness=None
            def eligible(a,t,b):
                return y-h*.5<=t<y+h*.5 and hypot(a-x,b-z)<=r
            for (a,t,b),source in flood.items():
                d=hypot(a-x,b-z)
                if d>=visible or abs(t-y)>max(h*.5,140):continue
                best=min(d,best)
                gap,high=self.visual(a,t,b)
                if gap<=35 and high<=40 and y-h*.5<=t<y+h*.5:
                    visible=d;witness=(a,t,b)
            # Follow short overlapping discs from a connected seed. Retain
            # the actual final height, not the marker's center height.
            if witness and visible>r*.75:
                # A narrow recess may line up between grid stations.
                # Test a local lattice whose seed is directly connected to
                # a flood sample on the field side of the wall.
                for a in range(round((x-r)/20)*20,round((x+r)/20)*20+1,20):
                    for b in range(round((z-r)/20)*20,round((z+r)/20)*20+1,20):
                        d=hypot(a-x,b-z)
                        if d>=visible:continue
                        for t in self.probe(a,b,radius):
                            if not y-h*.5<=t<y+h*.5:continue
                            i,k=round(a/step)*step,round(b/step)*step
                            if not any((xx,u,zz) in flood and abs(u-t)<step*.72 and hypot(a-xx,b-zz)<=step
                                       and any(abs(mid-.5*(t+u))<step*.46 for mid in self.probe((xx+a)/2,(zz+b)/2,radius))
                                       for xx in (i-step,i,i+step) for zz in (k-step,k,k+step)
                                       for u in self.probe(xx,zz,radius)):continue
                            gap,high=self.visual(a,t,b)
                            if gap<=35 and high<=40:visible=d;witness=(a,t,b)
            if witness:
                for delta in (20,8,3,1):
                    for _ in range(20):
                        a,t,b=witness;opts=[]
                        for i,k in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
                            xx,zz=a+i*delta,b+k*delta
                            d=hypot(xx-x,zz-z)
                            if d>=visible:continue
                            for yy in self.probe(xx,zz,radius):
                                if abs(yy-t)>.92*hypot(i*delta,k*delta) or not y-h*.5<=yy<y+h*.5:continue
                                gap,high=self.visual(xx,yy,zz)
                                if gap<=35 and high<=40:opts.append((d,(xx,yy,zz)))
                        if not opts:break
                        visible,witness=min(opts)
            result[label]=dict(position=[x,y,z],radius=r,height=h,coarseDistance=round(best,2),
                offsetXZ=round(visible,2),stand=witness,inside=bool(witness and eligible(*witness)))
        return result
    def routes(self, paths=None):
        results={}
        for peer,_,p in self.gates:
            n=self.number
            path=[p[::2]]+(paths or APPROACH[n])[peer]
            if (n,peer) not in [(7,5),(8,7)]:path.append(HUBS[n])
            old=None;peak=0;worst=None;blocked=[];hidden=[];pts=[]
            for x,z in sample(path,20):
                h=min(self.levels(x,z),key=lambda y:abs(y-(old[1] if old else p[1])),default=None)
                if h is None:
                    blocked.append([round(x),round(z),"gap"]);continue
                hit=self.blocked(x,h,z)
                if hit:blocked.append([round(x),round(z),hit])
                y,top=self.visual(x,h,z)
                if y>35 or top>60:hidden.append([round(x),round(z),round(h),round(y),round(top)])
                if old:
                    ang=degrees(atan2(abs(h-old[1]),dist(old[::2],(x,z))))
                    if ang>peak:peak=ang;worst=[round(x),round(z)]
                old=(x,h,z);pts.append(old)
            results[str(peer)]=dict(count=len(pts),maxSlope=round(peak,2),worst=worst,
                blocks=len(blocked),first=blocked[:3],visual=len(hidden),examples=hidden[:3],end=pts[-1])
        return results
