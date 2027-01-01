"""Reproduce the linked 1.2.8 launch checks with private local inputs, or check the public ledger."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from linked_model import profiles
from native_index import records, require
from startup_model import REGIONS, catalog
from startup_policy import admission, happy, watched, matrix, service_cases
from startup_tables import DATA, HOOKS, verify
from verify_ports import images

SAMPLE = {"GpResultReplay","SharedPlayerClockReplay","GqValidateHook","OutfitClearHook",
          "EditPollHook5","KeyPadHook6","HanPanelHook6","StartModInputHook","FittingHook",
          "unified_upper_entry"}


def profile(pin,blob,image,expected,addresses=None,full=False):
    reg = pin["region"]
    order,tests,items = expected
    bank = catalog(reg)
    m = happy(pin,blob,image,bank)
    require([k for k,v in sorted(m.active.items(),key=lambda pair:pair[1][2])]==order,
            "Registration order changed")
    guards = watched(pin,blob,image,bank)
    require({p:y for p,y in guards.items() if y!="fingerprint"}==
            {p:r["via"] for (k,p),r in tests.items() if k=="word"},"Guard coverage changed")
    controls = admission(pin,blob,image,bank,m)
    memory = service_cases(pin,blob,image,bank,m)
    if full:
        selected = None
    elif addresses:
        selected = set(addresses)
        require(selected<={p for k,p in tests},"Unknown or fingerprint-only test input")
    else:
        selected = {p for p,r in bank.items() if r[0] in SAMPLE}
        # The independent charged-slash guard can turn off a feature while retaining every hook.
        other = [p for (k,p),r in tests.items() if k=="word" and
                 not items[r["effect"]]["absent"] and items[r["effect"]]["state"]["refused"]==2]
        require(len(other)==1 and len(selected)==len(SAMPLE)-(reg!="jpn"),"Incomplete controls")
        selected.update(other)
    seen = set()
    for kind,p,value in matrix(pin,blob,image,bank,guards,sites=selected):
        row = tests[kind,p]
        require(value==items[row["effect"]],f"{reg} {pin['platform']} {kind} {p:#010x} changed")
        seen.add((kind,p))
    require(seen=={(k,p) for k,p in tests if selected is None or p in selected},"Short execution")
    counts = Counter(k for k,p in seen)
    return dict(region=reg,platform=pin["platform"],elf=pin["linked_elf"],hooks=len(order),
                constructors=len(m.constructors),registered_destructors=len(m.destructors),
                controls=controls,memory=memory,cases=dict(counts),full=full)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,help="Private program configuration")
    p.add_argument("--linked",type=Path,help="Directory with the four pinned ELF files")
    p.add_argument("--region",choices=REGIONS)
    p.add_argument("--platform",choices=("Azahar","Luma3DS"))
    group = p.add_mutually_exclusive_group()
    group.add_argument("--matrix",action="store_true",help="All SDK refusals and observed word controls")
    group.add_argument("--site",type=lambda s:int(s,0),action="append",help="Region-specific test address")
    args = p.parse_args()
    replay = bool(args.config or args.linked or args.region or args.platform or args.matrix or args.site)
    if replay and not (args.config and args.linked):
        p.error("A linked run needs --config and --linked")
    if args.site and not args.region:
        p.error("Specify the region for a test address")
    expected = verify()
    result = dict(callbacks=sum(1 for _ in records(HOOKS)),
                  regions={reg:dict(sites=len(o),cases=len(t),outcomes=len(e))
                           for reg,(o,t,e) in expected.items()},linked=[])
    if replay:
        stock = images(args.config)
        checks = json.loads((DATA/"startup.json").read_text(encoding="utf8"))["profiles"]
        for pin,blob in profiles(args.linked):
            r = pin["region"]
            if (not args.region or r==args.region) and (not args.platform or pin["platform"]==args.platform):
                actual = profile(pin,blob,stock[r],expected[r],args.site,args.matrix)
                reference = checks[r+"-"+pin["platform"]].copy()
                if not args.matrix:
                    reference.update(cases=actual["cases"],full=False)
                require(actual==reference,"Admission or service counts changed")
                result["linked"].append(actual)
        require(len(result["linked"])==(1 if args.region else 3)*(1 if args.platform else 2),
                "Missing requested profile")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
