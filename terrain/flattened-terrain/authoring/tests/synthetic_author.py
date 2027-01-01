"""Exercise migrated geometry and visual helpers using only invented geometry."""
from struct import pack_into
import numpy as np
from area_geometry import Layer
from check_d import Mesh
from compact_d import strip
from grade import ledge, LOW, TOP
from parts_b import grid
from weave_m import basis, tone
from world import ramp


def main():
    samples = np.asarray([[0., 0., 0.], [10., 10., 0.], [0., 0., 10.]])
    layer = object.__new__(Layer)
    layer.v = samples
    layer.f = np.asarray([[0, 1, 2]], dtype=int)
    mesh = Mesh(layer)
    y, found = mesh.find(np.asarray([[2., 20., 3.], [30., 0., 30.]]))
    assert abs(y[0] - 2.) < 1.e-8 and found[0] == 0 and found[1] == -1
    assert np.isnan(y[1])

    desc = bytearray(48)
    pack_into('<3f', desc, 8, -2., -2., -2.)
    pack_into('<3f', desc, 24, 12., 12., 12.)
    pack_into('<HH', desc, 40, 2, 2)
    encoded, refs, peak = grid(desc, [(0, 65535)], samples, layer.f)
    assert refs == 4 and peak == 1 and len(encoded) == 48 + 4*8 + 4 + 4*2 + 28

    faces = np.asarray([[0, 1, 2], [2, 1, 3], [4, 5, 6]], dtype=np.int32)
    result = strip(faces)
    assert result.size >= 7
    assert np.allclose(ramp(np.array([-1., .5, 2.])), [0., .5, 1.])
    assert np.logical_and(ledge(samples) >= LOW, ledge(samples) <= TOP).all()
    projected = basis(samples)
    assert projected.shape == (3, 2) and np.isfinite(projected).all()
    assert np.allclose(projected[0], [19.858, -33.93])
    brightness = tone(samples)
    assert brightness.shape == (3,) and np.all((brightness > 0.) & (brightness < 255.))
    print('PASS synthetic ground support, collision grid, strip winding, grade, UV and lighting')


if __name__ == '__main__':
    main()
