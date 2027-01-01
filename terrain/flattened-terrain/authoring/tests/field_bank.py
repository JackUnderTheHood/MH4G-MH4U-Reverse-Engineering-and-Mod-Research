"""Independent checks for the added 07 bank and its surrounding geometry."""
from collections import defaultdict
import math

from field_routes import LINES, buried_walls, check_grade_band, move, plane, under_bank
from steppe_data import sbc_geometry
from steppe_mesh import normal, unit
from verify_atlas import triangle
from verify_patch import check, dot


def clip_axis(poly, index, limit, side):
    selected = []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        s, t = side*(a[index]-limit), side*(b[index]-limit)
        if s >= 0:
            selected.append(a)
        if s*t < 0:
            selected.append(tuple(x+(z-x)*s/(s-t) for x, z in zip(a, b)))
    return selected


def boxes():
    # Enclose all five lanes plus a 75-unit buffer in each coordinate.
    for key in ("east", "south", "foot"):
        path = LINES[key]
        xpad, zpad = (75, 235) if key == "east" else (555, 75)
        for (x1, z1), (x2, z2) in zip(path, path[1:]):
            yield ((0, min(x1, x2)-xpad, 1), (0, max(x1, x2)+xpad, -1),
                   (2, min(z1, z2)-zpad, 1), (2, max(z1, z2)+zpad, -1))


def buffered_faces(faces):
    for tri in faces:
        for box in boxes():
            poly = list(tri)
            for k, num, side in box:
                poly = clip_axis(poly, k, num, side)
                if not poly:
                    break
            if poly:
                yield poly


def bank_quality(data, local, bank, current):
    smooth = set()
    check_grade_band(bank, smooth)
    edges = defaultdict(list)
    normals = [unit(normal(t)) for t in bank]
    for j, t in enumerate(bank):
        for a, b in zip(t, t[1:]+t[:1]):
            edges[tuple(sorted((a, b)))].append(j)
    check(all(len(pair) in (1, 2) for pair in edges.values()), "non-manifold bank")
    bends, inner = [], []
    for ids in edges.values():
        if len(ids) < 2:
            continue
        i, j = ids
        degrees = math.degrees(math.acos(min(1, max(-1, dot(normals[i], normals[j])))))
        bends.append(degrees)
        if i in smooth and j in smooth:
            inner.append(degrees)
    check(len(bends) == 396 and inner, "bank connectivity")
    slopes = [triangle(t, (0, 1, 2))[1] for t in bank]
    stats = dict(edges=len(bends), maxDegrees=max(bends), averageDegrees=sum(bends)/len(bends),
                 routeEdges=len(inner), maxRouteBend=max(inner), over22=sum(a > 22 for a in bends),
                 maxGradeIncludingShoulders=max(slopes))
    # Count overlaps with the local platform at the preview placement. Its
    # original geometry extends beyond the added footprint in places.
    p, faces = sbc_geometry(local["m01a07d-k00-a-g00"])
    placed = move(p, (-26, 4046.01, -610))
    kg = [[placed[k] for k in ids] for ids in faces]
    outside = sum(not any(plane(tri, x, z) is not None for tri in bank) for x, y, z in placed)
    margins = [under_bank(bank, poly) for poly in kg]
    stats["placedGround"] = dict(faces=len(faces), originalVertices=len(placed), verticesOutside=outside,
                                 minCoverOnOverlap=min(margins), protrudingFaces=sum(x < 0 for x in margins))
    selected = buried_walls(data, local)
    selected["local_ground"] = kg
    nearby = {k: min(under_bank(bank, f) for f in buffered_faces(group)) for k, group in selected.items()}
    stats["bufferedCover"] = nearby
    if current:
        check(max(bends) < 20 and max(inner) < 16 and max(slopes) < 43, "new bank slope or crease")
        check(min(margins) > 20 and min(nearby.values()) > 44, "platform or wall intrudes into new bank")
    return stats
