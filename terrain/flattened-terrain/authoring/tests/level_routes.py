"""Geometric probes on decoded Steppe release members. No runtime input."""
from collections import Counter, defaultdict, deque
from math import ceil, hypot, degrees, atan2, dist, sin, cos, pi

from field_gates import panels, endpoint
from field_routes import Geometry, LINES, obstruction, sample
from steppe_data import sbc_geometry, parts
from verify_patch import check, seams
from verify_overlap import model_faces

FOUR = {
    "09 to west court": [(-50,-3450), (0,-2700), (-130,-2240), (-840,-1440),
                         (-1280,-620), (-1300,620), (-1100,1310)],
    "Court to 08": [(-1100,1310), (410,1520), (1470,2020), (2250,3200)],
    "09 to 02": [(-50,-3450), (0,-2700), (-130,-2240), (-1560,-1120),
                 (-2550,-440), (-3780,790), (-4457,1305)],
    "09 to 07": [(-50,-3450), (440,-3190), (1080,-3190), (1690,-3200),
                 (2640,-3310), (3800,-3510), (5052,-4050)],
}
SEVEN = {**LINES, "foot": LINES["foot"]+[(0,-2250)]}


class Room:
    def __init__(self, number, members, local=True):
        self.number = number
        self.g, self.w, self.m, self.layers = (Geometry(54) for i in range(4))
        self.g.add("g00", members["g00"])
        self.w.add("w00", members["w00"])
        self.w.add("w00-shell", members["w00-shell"])
        for key in ("g00-shell", "cam"):
            self.layers.add(key, members[key])
        self.roles = {name: [role for _,_,_,_,count,_,_,role in parts(members[name]) for i in range(count)]
                      for name in ("g00", "w00", "w00-shell")}
        self.local = local
        for name in (["m01a07d", "m01a07d-light", "m01a07d-nolight"] if number==7 else ["m01a04d"]):
            for i, tri in enumerate(model_faces(members[name])):
                lo, hi = (-2800,2450) if number==4 else (7600,9700)
                if max(p[1] for p in tri)<lo or min(p[1] for p in tri)>hi:
                    continue
                self.m.insert(name, i, list(tri))
        if number==4 and local:
            for name,shift in [("k00m00",(2000,-600,-1500)),("k01m00",(600,-800,-200))]:
                self.m.add(name, members[name], shift, model=True)
        self.exits, self.gates = seams.read_info(members[f"m01a{number:02d}d-info"])

    def levels(self,x,z):
        skip = (0,17) if self.number==7 else (3,)
        heights = sorted((y for y,_,(i,k) in self.g.heights(x,z) if k not in skip and
                          (self.local or not self.roles["g00"][i])), reverse=True)
        # Group touching and near-coincident variants. Retain the lower
        # channel if a separate overhead deck clears the height gauge.
        last = None
        for y in heights:
            if last is None or last-y>=220:
                yield y
            last = y

    def blocked(self,x,y,z,radius=74):
        for tag,(i,k),t in self.w.nearby(x,z):
            if not self.local and self.roles[tag][i]:
                continue
            if obstruction(t,x,y,z,radius,220):
                return tag,i,k

    def visual(self,x,y,z):
        hits = [v-y for v,tag,j in self.m.heights(x,z,True) if y-180<v<y+500]
        return min(map(abs,hits), default=10000),max(hits,default=-10000)

    def flood(self,step=80,radius=74):
        # Adjacent discs overlap. The short links bound sampled slope,
        # not the engine's actual step height, radius, or action choice.
        cache = {}
        seen = {}
        todo = deque()
        def valid(x,z):
            key = x,z
            if key not in cache:
                cache[key] = tuple(y for y in self.levels(x,z) if not self.blocked(x,y,z,radius))
            return cache[key]
        for peer,_,(x,y,z) in self.gates:
            a,b = (round(u/step)*step for u in (x,z))
            for h in valid(a,b):
                if abs(h-y)<140 and (a,h,b) not in seen:
                    seen[a,h,b] = peer
                    todo.append((a,h,b))
        while todo:
            x,y,z = todo.popleft()
            for a,b in ((x+step,z),(x-step,z),(x,z+step),(x,z-step)):
                for h in valid(a,b):
                    if abs(h-y)>step*.90 or (a,h,b) in seen:
                        continue
                    seen[a,h,b]=seen[x,y,z]
                    todo.append((a,h,b))
        return seen

    def stands(self,sites,step=80,radius=74):
        grid=self.flood(step,radius)
        by_xz=defaultdict(list)
        for (x,y,z),peer in grid.items():
            by_xz[x,z].append(y)
        result=[]
        for label,(x,y,z) in sites.items():
            best, visible = 1e6, 1e6
            witness=None
            for a in range(round(x/step)-6,round(x/step)+7):
                for b in range(round(z/step)-6,round(z/step)+7):
                    for height in by_xz.get((a*step,b*step),()):
                        if abs(height-y)>125:
                            continue
                        d=hypot(a*step-x,b*step-z)
                        best=min(best,d)
                        if d>=visible:
                            continue
                        gap,high=self.visual(a*step,height,b*step)
                        if gap<=35 and high<=35:
                            visible=d
                            witness=[a*step,round(height,2),b*step]
            if witness:
                a,h,b=witness
                # A cell on one side of a corner can converge to the wrong
                # side of that corner. Also probe the 20-unit lattice where
                # it is covered by a clear, connected 80-unit parent disc.
                if visible>150:
                    for i in range(20*round((x-250)/20),20*round((x+260)/20),20):
                        for j in range(20*round((z-250)/20),20*round((z+260)/20),20):
                            r=hypot(i-x,j-z)
                            if not 25<r<visible:
                                continue
                            parent=round(i/step)*step,round(j/step)*step
                            if parent not in by_xz:
                                continue
                            for v in self.levels(i,j):
                                if abs(v-y)>125 or min(abs(v-next_y) for next_y in by_xz[parent])>.92*hypot(i-parent[0],j-parent[1])+.01:
                                    continue
                                if self.blocked(i,v,j,radius):
                                    continue
                                gap,high=self.visual(i,v,j)
                                if gap<=35 and high<=35:
                                    visible,a,h,b=r,i,v,j
                # Follow short, overlapping steps from the connected grid. A
                # finer search avoids a full-cell error at a wall-side site.
                for spacing in (20,8,3,1):
                    for _ in range(12):
                        choices=[]
                        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                            i,j=a+spacing*dx,b+spacing*dz
                            r=hypot(i-x,j-z)
                            if r>=visible:
                                continue
                            for v in self.levels(i,j):
                                if abs(v-y)>125 or abs(v-h)>max(3,.92*hypot(a-i,b-j)) or self.blocked(i,v,j,radius):
                                    continue
                                gap,high=self.visual(i,v,j)
                                if gap<=35 and high<=35:
                                    choices.append((r,i,v,j))
                        if not choices:
                            break
                        visible,a,h,b=min(choices)
                witness=[a,round(h,3),b]
            result.append(dict(site=label,gridDistance=round(best,2),distance=round(visible,2),stand=witness))
        return len(grid),result


def trace(room, line, step, base=None):
    """Follow the highest play surface and check independent model and wall streams."""
    last = None
    lo, hi, max_grade, count = 1e6, -1e6, 0, 0
    visual = protrusion = stock_walls = 0
    for x,z in sample(line, step):
        y = next(room.levels(x,z), None)
        check(y is not None, f"Missing ground at {(x,z)}")
        if room.number == 7:
            hits = {name for h,name,_ in room.layers.heights(x,z) if abs(h-y) < .001}
            check(y == 8000 and hits == {"cam","g00-shell"}, "Missing secondary support")
        if last:
            px,py,pz = last
            max_grade = max(max_grade, degrees(atan2(abs(y-py),hypot(x-px,z-pz))))
        last = x,y,z
        lo,hi = min(lo,y),max(hi,y)
        count += 1
        gap,high = room.visual(x,y,z)
        if high > 35:
            check(base is not None, f"Visible obstruction at {last} ({high})")
            old = next(base.levels(x,z))
            check(base.visual(x,old,z)[1] >= high-1, "New visual obstruction near a gate")
        visual,protrusion = max(visual,gap),max(protrusion,high)
        wall = room.blocked(x,y,z)
        if wall:
            check(base is not None and base.blocked(x,next(base.levels(x,z)),z)==wall,
                  f"New obstruction at {last} ({wall})")
            stock_walls += 1
    check(visual <= 25 and max_grade < 37, f"Mismatch or abrupt step at {line}: {visual} / {max_grade}")
    return dict(samples=count, minY=round(lo,3), maxY=round(hi,3), maxGrade=round(max_grade,3),
                maxVisualGap=round(visual,3), highestOverlap=round(protrusion,3),
                stockWallSamples=stock_walls)


def routes(number, original, edited):
    result = {}
    room = Room(number, edited)
    base = Room(number, original) if number == 4 else None
    old, faces = sbc_geometry(original["w00"])
    new, now = sbc_geometry(edited["w00"])
    check(faces == now, "Outer panels reindexed")
    pairs = panels(number, {"w00":(None,old,new,faces,[])}, original["w00"])
    result["gates"] = gates = {}
    for peer,tag,(x,y,z) in room.gates:
        a,_,b = next(p for dest,t,p in room.exits if peer==dest and t==tag)
        u,v = a-x,b-z
        length = hypot(u,v)
        u,v = u/length,v/length
        gates[peer] = rows = []
        for offset in (-160,-80,0,80,160):
            def xy(d):
                return x+u*d-v*offset,z+v*d+u*offset
            distance, ids = endpoint(*xy(0),u,v,length,pairs)
            path = [xy(-220),xy(distance-90)]
            allow = base if number==4 and peer in (2,8) else None
            line = trace(room,path,10,allow)
            if number==7 or peer==9:
                check(abs(line["minY"]-y) < .1 and abs(line["maxY"]-y) < .1,
                      f"Uneven arrival strip at {peer} / {offset}")
            if line["stockWallSamples"]:
                check(number==4 and peer==2 and offset==160, "Blocked gate corridor")
            rows.append(dict(offset=offset, panel=ids, distance=round(distance,2), **line))
    result["paths"] = paths = {}
    for name, path in (SEVEN if number==7 else FOUR).items():
        paths[name] = []
        for offset in (-160,0,160):
            test = [(x+offset*(name!="east"),z+offset*(name=="east")) for x,z in path]
            line = trace(room,test,25)
            if name=="09 to west court" and offset==0:
                check(-208 <= line["minY"] <= line["maxY"] <= -190 and line["maxGrade"] < 6,
                      "Raised basin profile")
            paths[name].append(dict(offset=offset, **line))
    return result


def flood_check(members):
    room = Room(7,members)
    shell = room.w
    room.w = Geometry(54)
    room.w.add("w00", members["w00"])
    stride = 20
    cells = room.flood(stride,74)
    room.w = shell
    check(len(cells)>139000, "Restricted floor")
    # Measure one connected component from a single starting point. The
    # multi-source flood for gathering witnesses alone cannot establish this.
    seen = set()
    queue = deque([next(iter(cells))])
    peak = 0
    while queue:
        x,y,z = queue.popleft()
        if (x,y,z) in seen:
            continue
        seen.add((x,y,z))
        gap, high = room.visual(x,y,z)
        check(not room.blocked(x,y,z) and y==8000 and gap < .01 and high <= 35,
              f"Shell or render intrusion at {(x,y,z)}")
        peak = max(high,peak)
        for q in ((x-stride,y,z),(x+stride,y,z),(x,y,z-stride),(x,y,z+stride)):
            if q in cells and q not in seen:
                queue.append(q)
    check(len(seen)==len(cells) and len(set(cells.values()))==3, "Disconnected entrances")
    return dict(step=stride, radius=74, height=220, sampled=len(seen), highestDetail=round(peak,3))
