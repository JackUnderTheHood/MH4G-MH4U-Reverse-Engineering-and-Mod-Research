"""Q22 Guild Quest 100/30 journal model for offline editor development.

Works on immutable buffers. The command line uses synthetic data only. This
module does not locate, decrypt, sign or modify a game save or a live file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from struct import Struct
import argparse
import json

from character_journal import GUILD, MASK, Identity, Invalid, Page, check, exact, fnv, plan, select

STRIDE = 0x130
LEVEL = 0x129
EMPTY = bytes(STRIDE)
PAGES = Struct("<II")
FLAT = (0x32514E47,0x32514E47 ^ MASK)
NATIVE = (50,10)
CAPACITY = (100,30)
BANK = 0x9A90
PREFIX = {"jpn":(0xCA2E4,0xDD00),"usa":(0xCA2E8,0xDD04),"eur":(0xCA2E8,0xDD04)}


def occupied(row):
    return bool(exact(row,STRIDE)[LEVEL])


def identity(row):
    return exact(row,STRIDE)[24:32]


def find(rows,target):
    return next((i for i,r in enumerate(rows) if occupied(r) and identity(r) == identity(target)),None)


def present(rows):
    return tuple(r for r in rows if occupied(r))


def fit(rows,size):
    rows = tuple(rows)
    check(len(rows) <= size,"List capacity exceeded")
    return rows + (EMPTY,)*(size-len(rows))


@dataclass(frozen=True)
class Lists:
    temporary: tuple[bytes,...] = field(repr=False)
    registered: tuple[bytes,...] = field(repr=False)

    def __post_init__(self):
        check(self.sizes in (CAPACITY,NATIVE),"Expected a full journal or a pair of native windows")
        for rows in self.groups:
            check(isinstance(rows,tuple),"Use immutable rows")
            for row in rows:
                exact(row,STRIDE)

    @property
    def groups(self):
        return self.temporary,self.registered

    @property
    def sizes(self):
        return len(self.temporary),len(self.registered)

    @property
    def counts(self):
        return tuple(len(present(group)) for group in self.groups)

    def prefix(self):
        return Lists(self.temporary[:50],self.registered[:10])

    def body(self):
        check(self.sizes == CAPACITY,"Writing needs both expanded lists")
        return PAGES.pack(*FLAT)+b"".join(self.temporary+self.registered)

    def validate_for_edit(self):
        """Prefer refusal to ambiguous writes. Preserve raw rows on inspection."""
        check(self.sizes == CAPACITY,"Expected expanded lists")
        seen = set()
        for group in self.groups:
            check(fit(present(group),len(group)) == group,"Noncompact list or residual empty bytes")
            for row in present(group):
                key = identity(row)
                check(key not in seen,"Duplicate quest identity across occupied records")
                seen.add(key)

    def submit(self,indices,*,registered=False,promote=False):
        """Apply one selection as a transaction. The order is management order."""
        self.validate_for_edit()
        check(not (registered and promote),"Can only register temporary rows")
        selected = tuple(indices)
        source = present(self.groups[int(registered)])
        check(selected and all(type(i) is int and 0 <= i < len(source) for i in selected)
              and len(set(selected)) == len(selected),"Invalid selection")
        kept = tuple(row for i,row in enumerate(source) if i not in selected)
        if registered:
            return Lists(self.temporary,fit(kept,30))
        saved = present(self.registered)
        if promote:
            saved += tuple(row for i,row in enumerate(source) if i in selected)
        return Lists(fit(kept,100),fit(saved,30))


def native(temporary=(),registered=()):
    return Lists(fit(temporary,50),fit(registered,10))


def unpack(page):
    check(page.tag == GUILD,"Expected VGQ1")
    pages = PAGES.unpack_from(page.body)
    check(pages == FLAT or (pages[0] < 2 and pages[1] < 3),"Unknown page metadata in selected bank")
    raw = page.body[PAGES.size:]
    all_rows = tuple(raw[i:i+STRIDE] for i in range(0,len(raw),STRIDE))
    return pages,Lists(all_rows[:100],all_rows[100:])


def same_window(prefix,stored):
    return all(occupied(a) == occupied(b) and (not occupied(a) or a == b)
               for a,b in zip(prefix,stored,strict=True))


def abandoned(pool,live):
    """Narrow cold-load exception for a known batch. Never generalize to arbitrary unsaved rows."""
    original = present(live)
    n = len(original)
    return (n <= 20 and len(present(pool)) == 80+n and
            fnv(b"".join(pool[n:n+80])) == 0x7794A4A3 and pool[:n] == original)


def reconcile(page,live,*,cold=True):
    """Reproduce native-prefix precedence and the full projected registered-list exception."""
    check(live.sizes == NATIVE,"Require the two native windows")
    pages,stored = unpack(page)
    flat = pages == FLAT
    both = []
    for g,(src,prefix) in enumerate(zip(stored.groups,live.groups)):
        size = len(prefix)
        active = 0 if flat else pages[g]
        if flat and not g and cold and abandoned(src,prefix):
            src = fit(src[:50],100)
        windows = tuple(src[i:i+size] for i in range(0,len(src),size))
        if not flat and page.revision and not same_window(prefix,windows[active]):
            active = next((i for i,w in enumerate(windows) if same_window(prefix,w)),active)
        current = present(prefix)
        if flat and g and len(current) == size and len(present(src)) > size:
            positions = tuple(find(src,row) for row in prefix)
            if None not in positions:
                # The original lookup stops on the first match. Do not silently deduplicate.
                result = list(src)
                for i,row in zip(positions,prefix):
                    result[i] = row
                both.append(tuple(result))
                continue
        merged = list(current)
        for i,window in enumerate(windows):
            if i != active:
                for row in present(window):
                    if find(merged,row) is None:
                        merged.append(row)
        both.append(fit(merged,len(src)))
    return Lists(*both)


@dataclass(frozen=True)
class Loaded:
    page: Page
    lists: Lists
    migration: bool
    dirty: bool


def load(image,owner,live,previous=None):
    page = select(image,GUILD,owner,previous)
    data = reconcile(page,live)
    return Loaded(page,data,bool(page.revision and PAGES.unpack_from(page.body) != FLAT),
                  page.renamed or page.body != data.body())


def prepare(image,selected,updated,previous=None):
    """Return a proposed write and the prefix to apply only after successful read-back."""
    updated.validate_for_edit()
    check(selected.tag == GUILD,"Wrong target")
    unpack(selected)
    return plan(image,selected,updated.body(),previous),updated.prefix()


@dataclass(frozen=True)
class Counter:
    total: int
    number: int
    visible: int
    indices: tuple[int,...]

    @property
    def packed(self):
        return self.total << 16 | self.number << 8 | self.visible


def project(data,requested,*,revision,live,cache_pointers):
    """Check GqBoard prerequisites. Return indices in the canonical list, never fake game cache bytes."""
    data.validate_for_edit()
    check(type(requested) is int and 0 <= requested <= MASK,"Unsigned page required")
    total = data.counts[1]
    check(total > 10 and revision and live.sizes == NATIVE and live.counts[1] == 10,
          "Keep the stock board")
    slots = tuple(cache_pointers)
    check(len(slots) == 10 and slots[0] > 0 and all(p == slots[0] + i*0x128 for i,p in enumerate(slots)),
          "Ten contiguous native cache slots required")
    number = requested if requested < (total+7)//8 else 0
    first = 8*number
    return Counter(total,number,min(8,total-first),tuple((first+i)%total for i in range(10)))


def demo_row(key,level=1):
    """Synthetic bytes for exercising this codec. They are not a playable quest."""
    check(0 <= key < 1 << 64 and 1 <= level <= 255,"Invalid demo parameters")
    data = bytearray(STRIDE)
    data[24:32] = key.to_bytes(8,"little")
    data[LEVEL] = level
    return bytes(data)


def example():
    owner = Identity(1,bytes(range(1,25)))
    live = native([demo_row(i) for i in range(1,7)],[demo_row(i) for i in range(30,40)])
    start = load(None,owner,live)
    first,updated_prefix = prepare(None,start.page,start.lists)
    first_copy = first.preview()
    loaded = load(first_copy,owner,updated_prefix)
    edited = loaded.lists.submit((5,1,4),promote=True)
    second,new_prefix = prepare(first_copy,loaded.page,edited)
    other_copy = second.preview()
    check(load(other_copy,owner,new_prefix).lists == edited,"Round trip failed")
    check(select(other_copy[:-1],GUILD,owner) == first.page,"Expected fallback to the first bank")
    projection = project(edited,1,revision=second.page.revision,live=new_prefix,
                         cache_pointers=[0x10000+i*0x128 for i in range(10)])
    return {"synthetic":True, "first_bytes":len(first_copy), "paired_bytes":len(other_copy),
            "bank_offsets":[first.offset,second.offset], "counts":edited.counts,
            "checksums":[f"{int.from_bytes(w.data[36:40],'little'):08X}" for w in (first,second)],
            "last_page":projection.number, "visible":projection.visible, "cache_indices":projection.indices,
            "truncated_second_bank":"previous bank selected"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--example",action="store_true",required=True,help="run the in-memory example")
    p.parse_args()
    print(json.dumps(example(),indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
