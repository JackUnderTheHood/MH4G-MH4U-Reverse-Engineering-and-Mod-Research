"""Read structural metadata from in-memory appearance and terrain extensions."""
from __future__ import annotations

from dataclasses import dataclass, field
import struct

from character_journal import Identity, check, fnv, newer

MT_HEADER = struct.Struct("<4sIII24sI")
MT_COUNT = 1500
SIZES = (45048,51048)
ITEMS_END = MT_HEADER.size+MT_COUNT*30
U16 = struct.Struct("<H")
U32 = struct.Struct("<I")
VFT_RECORD = struct.Struct("<7I")
VFT_EDIT = struct.Struct("<3I")


@dataclass(frozen=True)
class Binding:
    witness: bytes = field(repr=False)
    donor: int
    tone: int

    @property
    def marker(self):
        return self.donor == 0 and self.witness[:4] == b"\xffMT2"

    @property
    def color_for_preset(self):
        return self.tone if self.donor and 1 <= (self.tone >> 16) <= 4 else 0


@dataclass(frozen=True)
class Bank:
    version: int
    bank: int
    revision: int
    owner: Identity
    sex: int
    data: bytes = field(repr=False)

    def binding(self,index):
        check(type(index) is int and 0 <= index < MT_COUNT,"Inventory index out of range")
        off = MT_HEADER.size+30*index
        tone = U32.unpack_from(self.data,ITEMS_END+4*index)[0] if self.version == 2 else 0
        return Binding(self.data[off:off+28],U16.unpack_from(self.data,off+28)[0],tone)

    def migrated(self):
        """Stage the v1 layout conversion in memory. Leave its revision unchanged."""
        if self.version == 2:
            return self.data
        prefix = b"MTG2"+U32.pack(2)+self.data[8:ITEMS_END]+bytes(4*MT_COUNT)
        return prefix+U32.pack(fnv(prefix))


def transmog(image,owner,legacy=None):
    """Validate and select an existing bank. Decline ambiguous name changes in this reader."""
    check(isinstance(owner,Identity),"An owner is required")
    expected = 2 if image is not None else 1
    source = image if expected == 2 else legacy
    if source is None:
        return None
    check(isinstance(source,bytes),"Expected a private byte buffer")
    selected = None
    size = SIZES[expected-1]
    for index in (0,1):
        bank = source[index*size:(index+1)*size]
        if len(bank) != size:
            continue
        magic,version,slot,revision,name,sex = MT_HEADER.unpack_from(bank)
        if (magic != (b"MTG2" if expected == 2 else b"MTG1") or version != expected or
                slot != owner.slot or not revision or sex > 1 or fnv(bank[:-4]) != U32.unpack(bank[-4:])[0]):
            continue
        if selected is None or newer(revision,selected.revision):
            selected = Bank(version,index,revision,Identity(slot,name),sex,bank)
    check(selected is not None,"No valid appearance bank")
    check(selected.owner == owner,"Owner changed. Review rename evidence separately")
    return selected


def vft(data):
    """Decode the VFT1 layout produced by terrain/shared/transfer.py, with range checks."""
    check(isinstance(data,bytes) and 8 <= len(data) < 0x8800 and data[:4] == b"VFT1","Invalid terrain header")
    count = U32.unpack_from(data,4)[0]
    index, cursor = {}, 8
    check(count <= (len(data)-8)//40,"Too many records")
    for _ in range(count):
        check(cursor+VFT_RECORD.size <= len(data),"Short terrain record")
        quest,stage,length,a,b,c,n = VFT_RECORD.unpack_from(data,cursor)
        cursor += VFT_RECORD.size
        check(quest <= 65535 and quest not in index and stage in (1,2,4,5,15,17,18),"Invalid quest or stage")
        check(0xC8 <= length <= 0x2800 and length%4 == 0,"Invalid member length")
        check(1 <= n <= 50 and cursor+VFT_EDIT.size*n <= len(data),"Invalid edit count or extent")
        edits = []
        for _ in range(n):
            at,prior,after = VFT_EDIT.unpack_from(data,cursor)
            cursor += VFT_EDIT.size
            check(0xC8 <= at <= length-4 and at%4 == 0 and prior != after and
                  (not edits or edits[-1][0] < at),"Invalid or repeated edit position")
            edits.append((at,prior,after))
        index[quest] = dict(quest=quest,stage=stage,length=length,headers=(a,b,c),edits=edits)
    check(cursor == len(data),"Trailing bytes in terrain table")
    return index


def rename_compatible(bank,profile,items):
    """Test the wardrobe's corroboration rule without changing a name or a file.

    The caller must have verified the current slot separately. Profile starts at
    the character's 24 name bytes. Items starts at the first 28-byte box record.
    """
    check(isinstance(bank,Bank) and isinstance(profile,bytes) and len(profile) >= 43,
          "Expected a selected bank and the appearance prefix")
    check(isinstance(items,bytes) and len(items) == 28*MT_COUNT,"Expected all native item witnesses")
    if bank.sex != profile[24]&1 or not U16.unpack_from(profile)[0]:
        return False
    marker,confirmed = False,0
    for i in range(MT_COUNT):
        saved = bank.binding(i)
        if saved.marker:
            if U32.unpack_from(saved.witness,4)[0] != fnv(profile[24:43]):
                return False
            marker = True
        if saved.donor:
            if saved.witness != items[i*28:(i+1)*28]:
                return False
            confirmed += U16.unpack_from(saved.witness,2)[0] > 10
    return confirmed >= (1 if marker else 2)


def kinsect_reachable(first,last,level,final):
    """Directed growth allowed by this appearance binding check. Levels are stored indices."""
    if not (0 <= level <= final <= 11 and 0 <= first <= 34 and 0 <= last <= 34):
        return False
    if first == last:
        return True
    if first >= 24 or last in (24,33,34) or level == final:
        return False
    family,root = divmod(first,12)
    if last < 24:
        dest_family,target = divmod(last,12)
    else:
        dest_family,leaf = divmod(last-25,4)
        target = 12+leaf
    if family != dest_family:
        return False
    children = ((1,2,5,8),(11,),(3,4),(12,14),(12,14),(6,7),
                (12,13),(12,13),(9,10),(13,14),(13,14),(15,),(),(),(),())
    threshold = (0,3,3,6,6,3,6,6,3,6,6,6,10,10,10,10)
    if not threshold[root] <= level < threshold[children[root][0]] or final < threshold[target]:
        return False
    pending = list(children[root])
    while pending:
        node = pending.pop()
        if node == target:
            return True
        pending.extend(children[node])
    return False
