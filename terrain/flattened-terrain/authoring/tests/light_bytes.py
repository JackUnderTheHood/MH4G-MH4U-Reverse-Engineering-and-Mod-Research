"""Check the colour stream directly against each exported MOD and its receipt."""
import hashlib
import struct


def expect(value, label):
    if not value:
        raise ValueError("Lighting: " + label)


def packed(options):
    expect(isinstance(options, list) and len(options) == 5 and all(type(i) is int for i in options),
           "a five-integer setting is required")
    version, enabled, strength, exposure, shade = options
    expect(version == 1 and enabled in (0, 1) and 0 <= strength <= 100 and
           -32 <= exposure <= 32 and 0 <= shade <= 100, "setting bounds")
    return struct.pack("<5i", *options)


def update(digest, project):
    options = project.get("Lighting")
    if project["Schema"] == 3:
        digest.update(b"MH4T/light/1\0" + packed(options))
    else:
        expect(project["Schema"] in (1, 2) and options is None, "unexpected settings in older file")
    return digest.hexdigest()


def read(d, offset):
    return struct.unpack_from("<I", d, offset)[0]


# Main model part IDs, from the original base texture bindings and the
# fixed designs. The last clearing is narrower than the general bed mask
# because parts 32 through 45 are locked by the independent nest check.
RECEIVERS = {
    4: set(range(6)) | {20, 21} | set(range(27, 69)),
    6: set(range(2, 27)) | set(range(37, 53)) | set(range(55, 62)) | {65, 67},
    9: {7, 12, 13, 18, 30, 31},
}


def require_colour_only(source, output, report, allowed):
    changed = verify(source, output, [1, 1, 80, 0, 65], report, moved=False, allowed_groups=allowed)
    expect(changed and changed == {k for k, (old, new) in enumerate(zip(source, output)) if old != new},
           "unexpected changes outside authenticated ground RGB")
    return changed


def verify(source, output, options, report, *, moved=True, allowed_groups=None):
    """Return only authenticated RGB byte offsets. All other bytes remain subject to the caller's checks."""
    if options is None and report is None:
        return set()
    if options is None:
        options = [1, 0, 80, 0, 65]
    hashed = hashlib.sha256(packed(options))
    expect(report and report["method"] == "terrain-light/1", "missing receipt")
    expect(report["enabled"] is bool(options[1]) and
           options[2:] == [report["strength"], report["exposure"], report["shade"]], "settings differ")
    expect(source[:5] == output[:5] == b"MOD\0\xe6" and len(source) == len(output), "layout")
    changed = set()
    lighter = darker = i = 0
    for part in range(struct.unpack_from("<H", source, 8)[0]):
        rec = read(source, 52) + part*48
        stride = source[rec+10]
        base = read(source, 56) + read(source, rec+16) + read(source, rec+12)*stride
        layout = (stride, read(source, rec+20))
        for j in range(struct.unpack_from("<H", source, rec+2)[0]):
            i += 1
            start = base + j*stride
            offset = start+24
            before, after = source[offset:offset+3], output[offset:offset+3]
            if stride < 27 or before == after:
                continue
            expect(options[1] and options[2] and layout in ((28, 0x59DC400B), (32, 0x3F78800C)), "format or disabled")
            if moved:
                expect(source[start+4:start+8] != output[start+4:start+8], "unmoved vertex")
            expect(allowed_groups is None or part in allowed_groups, f"unreviewed part {part}")
            expect(all(struct.unpack_from("<b", data, start+13)[0] >= 54 for data in (source, output)),
                   "non-ground normal")
            expect(max(before+after) <= 127, "colour range")
            shifts = [b-a for a, b in zip(before, after)]
            step = max(shifts, key=abs)
            expect(0 < abs(step) <= round((38+abs(options[3]))*options[2]/100), "unbounded correction")
            expect(all(max(0, min(127, a+step)) == b for a, b in zip(before, after)), "inconsistent channel shift")
            expect(source[offset+3:start+stride] == output[offset+3:start+stride], "alpha or trailing data")
            hashed.update(struct.pack("<ii", part, j) + after)
            lighter += step > 0
            darker += step < 0
            changed.update(n for n in range(offset, offset+3) if source[n] != output[n])
    expect(i == read(source, 12), "incomplete MOD scan")
    expect([lighter, darker, lighter+darker] == [report["brighter"], report["darker"], report["changed"]],
           "counts do not match actual bytes")
    expect(hashed.hexdigest() == report["sha256"], "part, local index and RGB digest")
    return changed
