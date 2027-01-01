"""Little-endian character journal framing. All operations take immutable buffers.

No game service, files, console IDs or character names are required for the
examples. Keep actual character bytes private. The checksum detects errors.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from struct import Struct, pack

HEADER = Struct("<4sII24sI")
GUILD = b"VGQ1"
OUTFIT = b"VLS2"
OLD_OUTFIT = b"VLS1"
SIZES = {GUILD:0x9A90, OUTFIT:0x142C, OLD_OUTFIT:0x48C}
MASK = 0xFFFFFFFF


class Invalid(ValueError):
    """The supplied bytes cannot be accepted for this owner and format."""


def check(condition, message):
    if not condition:
        raise Invalid(message)


def exact(b, n):
    check(isinstance(b,bytes) and len(b) == n, f"Expected exactly {n} bytes")
    return b


@dataclass(frozen=True)
class Identity:
    slot: int
    name: bytes = field(repr=False)

    def __post_init__(self):
        check(type(self.slot) is int and 0 <= self.slot < 3, "Character slot outside 0 through 2")
        exact(self.name,24)


@dataclass(frozen=True)
class Page:
    tag: bytes
    owner: Identity
    bank: int
    revision: int
    body: bytes = field(repr=False)
    renamed: bool = False

    def __post_init__(self):
        check(self.tag in SIZES and self.bank in (0,1), "Unsupported format or bank")
        check(isinstance(self.owner,Identity) and 0 <= self.revision <= MASK, "Invalid owner or revision")
        exact(self.body,SIZES[self.tag]-HEADER.size)


def fnv(data):
    value = 2166136261
    for octet in data:
        value = ((value ^ octet) * 16777619) & MASK
    return value


def checksum(raw):
    """Hash one bank. Omit the checksum field entirely, including its four positions."""
    check(len(raw) >= HEADER.size, "Truncated header")
    return fnv(raw[:36]+raw[40:])


def encode(page):
    """Serialize one page, including legacy synthetic fixtures."""
    check(page.revision != 0, "Revision zero is reserved for a missing file")
    h = HEADER.pack(page.tag,page.revision,page.owner.slot,page.owner.name,0)
    raw = h+page.body
    return h[:36]+pack("<I",checksum(raw))+page.body


def decode(raw, tag, owner, bank, previous=None):
    check(tag in SIZES, "Unknown journal")
    exact(raw,SIZES[tag])
    magic, revision, slot, token, saved = HEADER.unpack_from(raw)
    check(magic == tag and revision, "Incorrect tag or zero revision")
    check(slot == owner.slot, "Different slot")
    if previous is not None:
        exact(previous,24)
    check(token == owner.name or token == previous, "Different owner")
    check(saved == checksum(raw), "Failed bank checksum")
    return Page(tag,owner,bank,revision,raw[HEADER.size:],token != owner.name)


def newer(a,b):
    return 0 < ((a-b) & MASK) < 0x80000000


def select(image,tag,owner,previous=None):
    """None means absent. An existing empty or unreadable journal is a different state."""
    check(tag in SIZES and isinstance(owner,Identity), "Unknown journal or owner")
    n = SIZES[tag]
    if image is None:
        return Page(tag,owner,1,0,bytes(n-HEADER.size))
    check(isinstance(image,bytes), "Supply immutable bytes or None")
    choices = []
    for i in range(2):
        try:
            choices.append(decode(image[i*n:(i+1)*n],tag,owner,i,previous))
        except Invalid:
            continue
    check(choices,"No complete, valid bank matches this owner")
    result = choices[0]
    if len(choices) == 2 and newer(choices[1].revision,result.revision):
        result = choices[1]
    return result


@dataclass(frozen=True)
class Write:
    offset: int
    data: bytes = field(repr=False)
    page: Page
    original: bytes | None = field(repr=False)

    def preview(self):
        """Return a copy with the selected range changed. Never write the source."""
        old = self.original if self.original is not None else b""
        out = old[:self.offset]+self.data+old[self.offset+len(self.data):]
        self.verify(out)
        return out

    def verify(self, image):
        """A stricter editor check than the plugin. Compare all bytes, including the old bank."""
        n = SIZES[self.page.tag]
        old = self.original if self.original is not None else b""
        expected = old[:self.offset]+self.data+old[self.offset+n:]
        check(isinstance(image,bytes) and image == expected, "Stored bytes changed or were truncated")
        check(select(image,self.page.tag,self.page.owner) == self.page, "Read-back selected another bank")


def plan(image,selected,body,previous=None,legacy=None):
    """Stage an alternate-bank update. Verify the caller's snapshot before constructing the bytes."""
    check(selected.tag != OLD_OUTFIT, "The old outfit journal is read-only")
    n = SIZES[selected.tag]
    check(image is None or len(image) <= 2*n, "Unknown journal suffix. Inspect separately")
    live = select(image,selected.tag,selected.owner,previous)
    if legacy is not None:
        check(image is None and selected.tag == OUTFIT, "Legacy import requires an absent VLS2 file")
        live = styles(None,selected.owner,legacy,previous)
    check(selected == live, "Stale or foreign journal state")
    target = selected.bank ^ 1
    revision = ((selected.revision+1) & MASK) or 1
    page = Page(selected.tag,selected.owner,target,revision,body)
    return Write(target*n,encode(page),page,image)


def styles(image,owner,legacy=None,previous=None):
    """Mirror the v2-first rule, copying the old look prefix only if v2 is missing."""
    chosen = select(image,OUTFIT,owner,previous)
    if chosen.revision or legacy is None:
        return chosen
    old = select(legacy,OLD_OUTFIT,owner,previous)
    data = bytearray(chosen.body)
    data[:len(old.body)] = old.body
    for i in range(40):
        start = 14*i
        kind, active = data[start+12:start+14]
        if active == 1 and 7 <= kind <= 20:
            index = kind-7
            ext = 1164-HEADER.size+80*i
            data[ext+2*index:ext+2*index+2] = data[start+10:start+12]
            data[ext+28:ext+30] = pack("<H",1<<index)
    return Page(OUTFIT,owner,1,old.revision,bytes(data),old.renamed)


def weapon(page,index,kind):
    """Return None for no remembered category. A remembered zero is different."""
    check(page.tag == OUTFIT and 0 <= index < 40 and 7 <= kind <= 20,"Wrong outfit or weapon kind")
    pos = 1164-HEADER.size+80*index
    slot = kind-7
    if not int.from_bytes(page.body[pos+28:pos+30],"little") & (1<<slot):
        return None
    return int.from_bytes(page.body[pos+slot*2:pos+slot*2+2],"little")
