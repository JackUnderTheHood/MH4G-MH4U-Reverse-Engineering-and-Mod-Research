"""Check the 15 source variants and compare arithmetic on synthetic integers.

Only public source text and Python host arithmetic are used. This check makes
no claim about which events can pass the native gates or result in healing.
"""
import hashlib
import importlib.util
from pathlib import Path
import re
import struct
import sys

TOP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOP / "tools"))
from stage import Sources, require

NEXT = {"jpn": 0xBD1C08, "usa": 0xBEBC30, "eur": 0xBEBC80}
TESTS = (-2147483648, -27, -1, 0, 1, 13, 14, 26, 27, 100, 1000, 2147483647)


def branches():
    sources = Sources()
    found = []
    for stage, obj in sorted(sources.index["stages"].items()):
        key = obj["sources"]["source/life_honing.cpp"]
        body = sources.public(key).decode("utf8")
        match = re.findall(r"case Formula:\s*(\{.+?\})\s*case Apply:", body, re.S)
        require(len(match) == 1, "Expected a single Formula handler")
        found.append((stage, key, match[0]))
    require(len(found) == 15 and len({key for _, key, _ in found}) == 8, "Unexpected source population")
    return found


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def compare():
    p = TOP / "equipment/honing-life/research/policy_model.py"
    spec = importlib.util.spec_from_file_location("life_policy", p)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    shapes, result = set(), []
    for stage, key, body in branches():
        region = stage.rsplit("-", 1)[1]
        continuation = f"0x{NEXT[region]:08x}"
        require(body.count(continuation) == 1, f"Check continuation at {stage}")
        shape = body.replace(continuation, "resume")
        shapes.add(shape)
        require("originalSp + 36, raw" in body and "const auto damage = static_cast<s32>(raw)" in body
                and "static_cast<float>(damage) * 0.075f" in body and "amount < 1 ? 1 : amount" in body,
                f"Unreviewed arithmetic in {stage}")
        result.append((stage, key, hashlib.sha256(body.encode()).hexdigest()))
    require(len(shapes) == 1 and hashlib.sha256(shapes.pop().encode()).hexdigest() == "1f98f2fb2824296d55180617ac2abf61014935ff206119b4bd0d664160f561fa",
            "The formula text changed. Review control flow before reusing this comparison.")
    values = []
    for n in TESTS:
        after_entry = max(1, int(f32(f32(n) * f32(0.075))))
        policy = model.recovery(n, life_selected=True, cooldown=0, eligible=True)
        require((policy == 0 and after_entry == 1) if n <= 0 else (policy == after_entry),
                f"Unexpected model result at input {n}")
        values.append((n, policy, after_entry))
    return result, values


if __name__ == "__main__":
    variants, values = compare()
    print("input\tpolicy\tarithmetic_after_entry")
    for row in values:
        print(*row, sep="\t")
    print(f"PASS  {len(variants)} pinned sources, {len(values)} numerical cases. Reachability unknown.")
