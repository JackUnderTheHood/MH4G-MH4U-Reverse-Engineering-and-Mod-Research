"""Generate the supplemental native palette from supplied local layout data."""
from struct import pack_into, unpack_from
from zlib import compress
import layout as lyt
from layout import digest

TABLE = (0xde0818, 0xdff050)

def build(before,home,code,western):
    old=lyt.archive_members(before)
    index=lyt.archive_members(home)
    key,=[k for k in index if k[0].endswith(r"\ui415") and k[1]==lyt.LAYOUT_TYPE]
    raw=lyt.read_member(home,index[key])
    created=[]
    def add(path,kind,data):
        assert len(path)<=63 and path not in {k[0] for k in lyt.archive_members(before)}
        created.append((path,kind,data))
    alias=bytearray(raw)
    for path,kind in index:
        if r"\texture\lby_color" not in path:continue
        alt=path.replace("lby_color","tm6_color")
        assert raw.count(path.encode())==1
        alias=alias.replace(path.encode(),alt.encode())
        add(alt,kind,lyt.read_member(home,index[path,kind]))
    assert len(created)==2
    groups=[(n,off) for n,k,off in lyt.layout_rows(raw)[0] if k==2]
    table=TABLE[western]
    rows=[]
    for i,(name,at) in enumerate(groups):
        orig,flags,size=unpack_from("<3I",code,table-0x100000+12*i)
        assert orig==lyt.name_key(name)
        alt=name.replace("ui415_","tm415_")
        assert name!=alt and raw.count(name.encode()+b"\0")==1
        offset=lyt.word(raw,at+12)
        alias[offset:offset+len(name)]=alt.encode()
        pack_into("<I",alias,at+8,lyt.name_key(alt))
        rows.append((lyt.name_key(alt),flags,size))
    assert len(rows)==10 and len(raw)==len(alias)
    assert [(n,i,a) for n,i,a in lyt.layout_rows(raw)[0] if i!=2]==[(n,i,a) for n,i,a in lyt.layout_rows(alias)[0] if i!=2]
    add(key[0].replace("ui415","tm415"),key[1],bytes(alias))
    # Preserve the original mixed 0x20/0xa0 flags, gaps and packed streams.
    head=12+80*len(old)
    result=bytearray(before[:head])+bytearray(80*len(created))
    result.extend(bytes((-len(result))%32))
    first=next(iter(old.values()))[1]
    shift=len(result)-first
    result.extend(before[first:])
    pack_into("<H",result,6,len(old)+len(created))
    for at,start,_,_ in old.values():
        pack_into("<I",result,at+76,start+shift)
    for i,(name,kind,data) in enumerate(created):
        packed=compress(data,9)
        pack_into("<64sIIII",result,head+80*i,name.encode(),kind,len(packed),len(data)|0x20000000,len(result))
        result.extend(packed)
    after=bytes(result)
    parsed=lyt.archive_members(after)
    for k,(at,start,n,flags) in old.items():
        assert parsed[k]==(at,start+shift,n,flags)
        assert before[start:start+n]==after[start+shift:start+shift+n]
    for name,kind,data in created:
        assert lyt.read_member(after,parsed[name,kind])==data
    return after, rows, dict(before=digest(before),after=digest(after),home=digest(home),
            members={n:digest(data) for n,_,data in created},groups=len(groups))

