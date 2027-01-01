"""Double-precision offline checks for the pinned m01a01 trial footprint.

Use independent half-plane clipping on the meshes in the rebuilt archives.
The C# implementation enumerates projected vertices and crossing edges.
"""
import math
import struct

from verify_patch import check, h, seams, u, vec


def model_faces(data):
    for i in range(h(data, 8)):
        rec = u(data, 52) + 48*i
        stream = u(data, 56) + u(data, rec+16)
        stride = data[rec+10]
        idx = struct.unpack_from("<%dH" % u(data, rec+28), data, u(data, 60)+2*u(data, rec+24))
        for j in range(len(idx)-2):
            ids = idx[j:j+3]
            if len(set(ids)) == 3:
                yield tuple(vec(data, stream+k*stride) for k in (ids if j % 2 == 0 else ids[::-1]))


def plane(t):
    (x0,y0,z0), (x1,y1,z1), (x2,y2,z2) = t
    det = (x1-x0)*(z2-z0)-(x2-x0)*(z1-z0)
    check(det < -1e-6, "unsupported vertical or inverted contact face")
    dx = ((y1-y0)*(z2-z0)-(y2-y0)*(z1-z0))/det
    dz = ((x1-x0)*(y2-y0)-(x2-x0)*(y1-y0))/det
    return lambda x,z: y0+(x-x0)*dx+(z-z0)*dz


def clip(poly, f):
    output = []
    for a,b in zip(poly, poly[1:]+poly[:1]):
        s,t = f(*a),f(*b)
        if s >= 0:
            output.append(a)
        if s < 0 < t or s > 0 > t:
            r = s/(s-t)
            output.append((a[0]+r*(b[0]-a[0]), a[1]+r*(b[1]-a[1])))
    return output


def area(p):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1])))/2


def common(a, b):
    # b must project to a triangle. a may be a vertical wall or a segment.
    poly = [(x,z) for x,y,z in a]
    for i in range(3):
        x,_,z = b[i]
        u,_,w = b[(i+1)%3]
        edge = lambda X,Z: (u-x)*(Z-z)-(w-z)*(X-x)
        direction = 1 if edge(*b[(i+2)%3][::2]) > 0 else -1
        poly = clip(poly, lambda X,Z: direction*edge(X,Z))
        if not poly:
            break
    return poly


def distance(p, a, b):
    dx,dz = b[0]-a[0], b[2]-a[2]
    x,z = p[0]-a[0], p[2]-a[2]
    t = max(0,min(1,(x*dx+z*dz)/max(1e-20,dx**2+dz**2)))
    return math.hypot(x-dx*t,z-dz*t)


def gap(a, b):
    if common(b,a):
        return 0
    return min(distance(p,t[i-1],t[i]) for q,t in ((a,b),(b,a)) for p in q for i in range(3))


def bounds(t):
    x,_,z = zip(*t)
    return min(x),min(z),max(x),max(z)


def wall_range(affected, walls):
    closest = math.inf
    for face in affected:
        x,z,X,Z = bounds(face)
        for wall, (u,v,U,V) in walls:
            if max(u-X,v-Z,x-U,z-V) >= closest:
                continue
            closest = min(closest,gap(face,wall))
    check(closest > 0, "affected face meets a wall in horizontal projection")
    return round(closest,6)


def compare(original, edited, cam, walls, key):
    check(len(original)==len(edited),"topology")
    changed = []
    polygons = straddling = corners = 0
    shifted = 0
    minimum = math.inf
    for i,(a,b) in enumerate(zip(original,edited)):
        if a == b:
            continue
        changed.append(a)
        check(all(p[::2]==q[::2] for p,q in zip(a,b)), "horizontal movement")
        y0,y1 = plane(a),plane(b)
        coverage = 0
        for j,t in enumerate(cam):
            p = common(t,a)
            if area(p)<1e-7:
                continue
            polygons += 1
            coverage += area(p)
            yc = plane(t)
            old = lambda x,z: yc(x,z)-y0(x,z)
            new = lambda x,z: yc(x,z)-y1(x,z)
            before = [old(*q) for q in p]
            after = [new(*q) for q in p]
            corners += len(p)
            minimum = min(minimum, min(map(abs,after)))
            check(all(v*w>0 and abs(w)>=0.0005 for v,w in zip(before,after)),
                  f"{key} face {i} crosses cam {j} at an overlap corner")
            if min(before)<0<max(before):
                straddling += 1
                shifted += area(clip(clip(p,old),lambda x,z:-new(x,z)))
                shifted += area(clip(clip(p,new),lambda x,z:-old(x,z)))
        check(abs(coverage-area([x[::2] for x in a]))<0.001, f"cam coverage at {key} face {i}")
    result = dict(changed_faces=len(changed),overlap_polygons=polygons,corner_occurrences=corners,
                  preexisting_straddling_pairs=straddling,corner_sign_changes=0,
                  shifted_order_area_sum_xz=round(shifted,6))
    if changed:
        result["min_abs_corner_gap"] = round(minimum,6)
        result["nearest_wall_xz"] = {k:wall_range(changed,v) for k,v in walls.items()}
    return result


def verify(original, edited):
    def layer(data, key):
        return seams.ground(data["m01a01d-a-"+key])[0]

    for key in ("cam", "w00", "w00-shell"):
        name = "m01a01d-a-"+key
        check(original[name]==edited[name], "changed fixed layer")
    cam = layer(original,"cam")
    walls = {key:[(t,bounds(t)) for t in layer(original,key)] for key in ("w00","w00-shell")}
    result = {}
    for key in ("g00","g00-shell","model"):
        def read(data):
            return list(model_faces(data["m01a01d"])) if key=="model" else layer(data,key)
        result[key] = compare(read(original),read(edited),cam,walls,key)
    return result
