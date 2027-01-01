"""Surface tests in local game coordinates. Preserve triangle identity across edits."""
import numpy as np

from area_data import check
from seaway_surface import samples


def basis(v, f, pos):
    a, b, c = v[f].transpose(1, 0, 2)
    u, w, d = b-a, c-a, pos-a
    det = u[:, 0]*w[:, 2]-w[:, 0]*u[:, 2]
    check((abs(det) > 1e-5).all(), "Invalid horizontal transfer face")
    s = (d[:, 0]*w[:, 2]-d[:, 2]*w[:, 0])/det
    t = (d[:, 2]*u[:, 0]-d[:, 0]*u[:, 2])/det
    return np.stack([1-s-t, s, t], 1)


def transfer(v, target, triangles, points):
    return (target[triangles]*basis(v, triangles, points)[:, :, None]).sum(axis=1)


def elevation(v, f, pos, mask, max_up=550):
    """Vertical nearest and highest hits, retaining all misses as infinity."""
    order = np.argsort(pos[:, 0])
    xs = pos[order, 0]
    near = np.full(len(pos), np.inf)
    high = np.full(len(pos), -np.inf)
    first = np.full(len(pos), -1)
    last = first.copy()
    for i in mask:
        tri = v[f[i]]
        a, b, c = tri
        u, w = b-a, c-a
        det = u[0]*w[2]-u[2]*w[0]
        if det >= -1e-5:
            continue
        lo, hi = np.searchsorted(xs, [tri[:, 0].min()-1e-5, tri[:, 0].max()+1e-5])
        if lo == hi:
            continue
        ids = order[lo:hi]
        z = pos[ids, 2]
        ids = ids[(z > tri[:, 2].min()-1e-5) & (z < tri[:, 2].max()+1e-5)]
        if not len(ids):
            continue
        d = pos[ids]-a
        s = (d[:, 0]*w[2]-d[:, 2]*w[0])/det
        t = (d[:, 2]*u[0]-d[:, 0]*u[2])/det
        take = (s >= -1e-6) & (t >= -1e-6) & (s+t < 1.000001)
        if not take.any():
            continue
        r = ids[take]
        delta = s[take]*u[1]+t[take]*w[1]-d[take, 1]
        pick = np.abs(delta) < np.abs(near[r])
        first[r[pick]] = i
        near[r[pick]] = delta[pick]
        pick = (delta > high[r]) & (delta < max_up)
        last[r[pick]] = i
        high[r[pick]] = delta[pick]
    return near, first, high, last


def points(a, b, mask, step=35):
    ids = np.flatnonzero(mask)
    f = a.f[ids]
    lo, hi = a.v[f].min((0, 1)), a.v[f].max((0, 1))
    x = np.arange(lo[0]+.476*step, hi[0], step)
    z = np.arange(lo[2]+.537*step, hi[2], step)
    out = np.vstack([np.column_stack([x[ix[1]], y, z[ix[0]], np.full(len(y), k)])
                     for k, ix, y, _ in samples(a.v, a.v, f, x, z, range(len(f)))])
    p, idx = out[:, :3], out[:, 3].astype(int)
    return p, transfer(a.v, b.v, f[idx], p), a.zones[ids[idx]]


def hit(sheet, pos, mask):
    diff, face, _, _ = elevation(sheet.v, sheet.f, pos, np.flatnonzero(mask))
    check(np.all(face >= 0), "Missed a required ground sample")
    p = np.array(pos, dtype=float)
    p[:, 1] += diff
    return p, face
