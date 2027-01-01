"""Read selected unencrypted filesystem members in place. Never modify a title."""
from pathlib import Path
from struct import unpack_from

TARGETS = {
    "usa": ("00126300", "00000002", "a6d5278c851b6a6695d28626ecb1b031cbaf59e7f92d0656ba0b5b509ecdfe3f"),
    "eur": ("00126100", "00000000", "4ffd2ebb8c7d212a8a33cd222ccc85e8e337db9ee1ea1467189899e485017722"),
}


def read(path, offset, size):
    if offset < 0 or size < 0:
        raise ValueError("Invalid RomFS read bounds")
    with path.open("rb") as src:
        src.seek(offset)
        data = src.read(size)
    if len(data) != size:
        raise ValueError("Short read from " + path.name)
    return data


class RomFS:
    def __init__(self, root, region, update):
        title, patch, _ = TARGETS[region]
        high = "0004000e" if update else "00040000"
        self.path = root / high / title / "content" / ((patch if update else "00000000") + ".app")
        hdr = read(self.path, 0, 512)
        if (hdr[256:260] != b"NCCH" or not hdr[0x18F] & 4 or
                int.from_bytes(hdr[0x118:0x120], "little") != int(high + title, 16)):
            raise ValueError("Unexpected program ID or unsupported content format")
        units, size = unpack_from("<2I", hdr, 0x1B0)
        start = units * 512
        limit = start + size * 512
        if limit > self.path.stat().st_size or read(self.path, start, 4) != b"IVFC":
            raise ValueError("Invalid RomFS bounds")
        # Both of the pinned v1.1 titles use a 4 KiB block before level 3.
        start += 4096
        h, _, _, d, ds, _, _, a, n, b = unpack_from("<10I", read(self.path, start, 40))
        if not (h == 40 <= d < d + ds <= a < a + n <= b <= 0x200000 and start + b <= limit):
            raise ValueError("Unexpected RomFS directory layout")
        dirs = read(self.path, start + d, ds)
        files = read(self.path, start + a, n)
        self.entries = {}
        i = 0
        while i < n:
            if i + 32 > n:
                raise ValueError("Truncated RomFS file metadata")
            di, _, offset, length, _, width = unpack_from("<IIQQII", files, i)
            if width % 2 or i + 32 + width > n or start + b + offset + length > limit:
                raise ValueError("Entry exceeds the declared RomFS size")
            first = files[i+32:i+32+width].decode("utf-16le")
            parts = [first]
            while di:
                if di + 24 > len(dirs):
                    raise ValueError("Directory offset exceeds the declared RomFS size")
                parent, *_, chars = unpack_from("<6I", dirs, di)
                if chars % 2 or di + 24 + chars > ds or len(parts) > 64:
                    raise ValueError("Invalid parent directory")
                parts.append(dirs[di+24:di+24+chars].decode("utf-16le"))
                di = parent
            if any(not part or part in (".", "..") or any(c in part for c in ("/", "\\", "\0"))
                   for part in parts):
                raise ValueError("Invalid RomFS path component")
            name = "/".join(reversed(parts))
            if name in self.entries:
                raise ValueError("Duplicate RomFS path")
            self.entries[name] = start + b + offset, length
            i += 32 + ((width + 3) & ~3)
            if i > n:
                raise ValueError("Invalid aligned RomFS file metadata size")

    def get(self, name):
        return read(self.path, *self.entries[name])


class Game:
    def __init__(self, root, region):
        self.base = RomFS(root, region, False)
        self.update = RomFS(root, region, True)
        self.models = {name.removeprefix("loc/") for name in self.base.entries.keys() | self.update.entries.keys()
                       if name.startswith(("data/pl_", "loc/data/pl_"))}

    def archive(self, loc, kind):
        path = f"{loc}/data/core_{kind}.arc"
        return self.get(path)

    def get(self, path):
        return (self.update if path in self.update.entries else self.base).get(path)
