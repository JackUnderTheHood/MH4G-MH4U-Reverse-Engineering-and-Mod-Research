"""ARC member replacement helper; caller supplies private original bytes."""
import zlib
from struct import pack_into
from verify_patch import layout

def reform(data,updates):
    records=layout.archive_members(data)
    buf=bytearray(data[:next(iter(records.values()))[1]])
    for key,(at,start,n,flags) in records.items():
        body=data[start:start+n]
        if key in updates:
            raw=updates[key]
            assert len(raw)<1<<24
            flags=(flags&0xff000000)|len(raw)
            body=zlib.compress(raw,6)
        pack_into('<III',buf,at+68,len(body),flags,len(buf))
        buf+=body
    blob=bytes(buf)
    check=layout.archive_members(blob)
    assert list(records)==list(check)
    for key,row in check.items():
        expected=updates[key] if key in updates else layout.read_member(data,records[key])
        assert layout.read_member(blob,row)==expected
    return blob
