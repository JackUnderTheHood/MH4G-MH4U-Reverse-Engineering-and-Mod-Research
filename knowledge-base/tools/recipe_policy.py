"""Check the two QoL combination consumers in each linked 1.2.8 pilot."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

from bounded_plugin import Leaf
from linked_model import FRAME, profiles
from native_index import require
from recipe_probes import lookup, Recipe
from startup_model import catalog
from verify_ports import images


def inspect(pin,blob,r,live):
    m = Leaf(pin,blob)
    bank = {v[0]:p for p,v in catalog(pin["region"]).items()}
    display,rate = r[10798]+0x10c,r[12503]+0x58
    require(bank["Q10DisplayReturn"]==display and bank["Q10RateReturn"]==rate,"Consumer hooks")
    toggle = m.find("_ZN3QoL12_GLOBAL__N_1L14successEnabledE",size=1)
    first,second = r[11797]+0xa4,r[11797]+0xd0
    origin = r["recipes"]
    counts = Counter()
    fmt = "<32I"

    def execute(on,ui,saved,pc,recipe,value,accepted,category):
        data = [0x40200000+i for i in range(32)]
        data[2] = value
        data[7] = recipe if not ui else origin-1
        data[9 if not ui else 10] = saved
        data[17] = recipe if ui else origin-1
        data[30] = pc
        m.put(FRAME,struct.pack(fmt,*data))
        m.put(toggle,bytes([on]))
        m.run(m.find("Q10DisplayReturnPolicy" if ui else "Q10RateReturnPolicy"),FRAME,0)
        data[16] = (display if ui else rate)+4
        data[18 if ui else 9] = 100 if on and accepted and value<=100 else value
        require(m.get(FRAME,128)==struct.pack(fmt,*data),"Unexpected frame writes")
        counts[category] += 1

    # Test every aligned in-range value and both sides of each end. Keep the
    # numeric interval separate from the entries selected by native data.
    for ui in (False,True):
        for i in range(255):
            p = origin+8*i
            execute(1,ui,0,first,p,57,True,"known" if p in live else "beyond")
        for delta in (-8,-1,1,7,8*168-1,8*168+1,8*255-1,8*255,8*256):
            execute(1,ui,0,first,origin+delta,57,False,"bad_address")
    for on,value in product((0,1),(0,1,55,99,100,101,0xffffffff)):
        for k in (0,1,2,3,4,0xffffffff):
            execute(on,True,k,0,origin,value,k<=3,"display")
        for mode,caller in product((0,1,2,0xffffffff),(first,second,first+4,second-4,0)):
            execute(on,False,mode,caller,origin,value,(mode,caller) in ((0,first),(1,second)),"rate")
    require(counts==dict(known=336,beyond=174,bad_address=18,display=84,rate=280),"Coverage")
    return dict(counts)


def survey(stock,guests):
    rows = lookup(stock)
    live = {g:{x[0] for x in Recipe(stock[g],g,r).data()[0].values()} for g,r in rows.items()}
    out = {}
    for pin,blob in guests:
        g = pin["region"]
        out[g+"-"+pin["platform"]] = inspect(pin,blob,rows[g],live[g])
    require(len(out)==6 and len(set(tuple(sorted(v.items())) for v in out.values()))==1,"Uneven coverage")
    return out


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(survey(images(args.config),profiles(args.linked)),sort_keys=True))
