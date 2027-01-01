"""Regenerate the regional entry comparison from local inputs. No network access."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import entry_match as engine
import regional_evidence as reach
import actor_probes as actors
import entry_checks
import class_directory
import type_methods
import viewer_data
import sqlite3
import resource_evidence as resources
import function_table as table
import native_index as ni
from native_index import ROOT, STRUCTURE, address, records, require
from verify_ports import images, render


def lines(path):
    for line, value in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        fields = value.partition("#")[0].split()
        if fields:
            yield line, fields


class Reference:
    """Look up exact US addresses and independently check the measured EUR address."""

    def __init__(self, folder, inputs):
        meta = table.sources()
        require(not folder.resolve().is_relative_to(ROOT.parent), "Keep the external reference outside the checkout")
        for name, checksum in meta["files"].items():
            path = folder / name
            require(path.resolve().is_relative_to(folder.resolve()) and ni.file_hash(path) == checksum,
                    f"Wrong reference file {name} for {table.REVISION}")
        versions = json.loads((folder / "config/versions.json").read_text(encoding="utf8"))["versions"]
        for i, (region, data) in enumerate(zip(engine.REGIONS, inputs, strict=True)):
            profile = meta["profiles"][region]
            require(len(data) == profile["bytes"] and hashlib.sha256(data).hexdigest() == profile["sha256"]
                    and hashlib.sha1(data, usedforsecurity=False).hexdigest() == profile["sha1"],
                    f"Stock identity mismatch for {region}")
            if i == 0:
                continue
            version, = [v for v in versions if v["program_id"] == profile["program_id"] and
                        v["code_sha1"] == profile["sha1"]]
            start, size = (int(x, 16) for x in version["segments"]["text"])
            low, length = (int(x, 16) for x in version["segments"]["rodata"])
            require((start, start + size) == (engine.BASE, engine.TEXT_END[i]) and
                    (low, low + length) == engine.RODATA[i] and int(version["code_size"], 16) == len(data)
                    and version["title_version"] == profile["title_version"]
                    and version["name"].split(" (")[0] == profile["dc_label"], f"Wrong {region} reference")

        bands = iter(lines(folder / table.DC_PATHS["eur"]))
        _, header = next(bands)
        require(header[0] == "text" and [int(v, 16) for v in header[1:]] ==
                [engine.BASE, engine.TEXT_END[1]], "Unexpected interval bounds")
        self.bands, self.starts = [], []
        previous = engine.BASE
        for number, (begin, end, shift) in bands:
            lo, hi, delta = int(begin, 16), int(end, 16), int(shift, 16)
            require(previous <= lo < hi <= engine.TEXT_END[1] and engine.BASE <= lo + delta
                    < hi + delta <= engine.TEXT_END[2], "Overlapping or invalid reference interval")
            self.starts.append(lo)
            self.bands.append((hi, delta, number))
            previous = hi
        self.entries = {}
        self.stats = Counter(intervals=len(self.bands))
        for group in ("main", "extra"):
            for line, parts in lines(folder / table.DC_PATHS[group]):
                if parts[0] == "address":
                    continue
                loc = int(parts[0], 16)
                self.stats[group] += 1
                if not engine.BASE <= loc < engine.TEXT_END[1]:
                    self.stats[group + "_outside_text"] += 1
                    continue
                require(loc not in self.entries, "Duplicate US reference entry")
                mode = parts[2] if group == "main" else parts[1]
                require(mode in ("arm", "thumb"), "Unknown instruction set in reference")
                self.entries[loc] = (group, line, mode)
                if self.interval(loc) is None:
                    self.stats[group + "_in_gap"] += 1
        self.symbols = {int(values[0], 16): number for number, values in lines(folder / table.DC_PATHS["symbol"])}

    def interval(self, us):
        i = bisect_right(self.starts, us) - 1
        if i < 0 or us >= self.bands[i][0]:
            return None
        return self.bands[i][1:]


def resolve(found, reference):
    """Reject conflicts before importing any of the reviewed answers."""
    pairs = {k: next(iter(opts)) for k, opts in found.items() if len(opts) == 1}
    holds = {k: "conflict" for k in found if k not in pairs}
    for k in engine.collisions(pairs):
        holds[k] = "collision"
    for k in engine.location_order(pairs):
        holds.setdefault(k, "order")
    for jp, (us, eu) in pairs.items():
        band = reference.interval(us + engine.BASE)
        if band and us + band[0] != eu:
            holds.setdefault(jp, "dc-conflict")
    return {k: v for k, v in pairs.items() if k not in holds}, holds


def extend(entries, found, images, reference, offers):
    """Add evidence after the original candidate pass, before consulting reviewed identities."""
    buffers = [engine.normalized(b[:n-engine.BASE]) for b, n in zip(images, engine.TEXT_END)]
    pairs, _ = resolve(found, reference)
    accepted = dict(pairs)
    entry_ends = {int(row[2],16): row[3] for row in entries}
    for key, alias, start, end, *_ in entries:
        pos = int(start,16)
        if pos not in offers:
            continue
        keys, method = offers[pos]
        jp, us, eu = (k-engine.BASE for k in keys)
        pair = us, eu
        size = min(engine.CAP, int(end,16) - pos + 4, len(buffers[0]) - jp)
        if size <= 0 or pos % 4:
            continue
        if jp in found:
            if pair in found[jp]:
                found[jp][pair][0].add(method)
            continue
        # Only fill empty searches. Never overrule a conflict or replace another match.
        band = reference.interval(keys[1])
        group, _, mode = reference.entries.get(keys[1], ("", "", ""))
        if group != "main" or mode != "arm" or not band or us + band[0] != eu:
            continue
        accepted[jp] = pair
    reject = engine.collisions(accepted) | set(engine.location_order(accepted))
    for jp, (us, eu) in accepted.items():
        if jp in found or jp in reject:
            continue
        pos = jp + engine.BASE
        method = offers[pos][1]
        proof = engine.Proof()
        proof.add(method)
        limit = min(engine.CAP, int(entry_ends[pos],16) - pos + 4)
        spans = tuple(engine.common(buffers[0], buffers[i], jp, v, limit)
                      for i,v in enumerate((us,eu),1))
        found[jp] = {(us,eu): (proof,spans)}
    after, _ = resolve(found, reference)
    require(all(after.get(k) == v for k,v in pairs.items()), "A path vote displaced an earlier pair")


def same_switch(images, starts, limit):
    """Check an inline ARM switch, all its relative targets and a unique unchanged body."""
    if limit < 12 or any(k < 0 or k % 4 or k+12 > len(b) for b,k in zip(images,starts)):
        return 0
    head = images[0][starts[0]:starts[0]+12]
    cmp, dispatch, branch = engine.words(head)
    if (cmp & 0xfff0ff00 != 0xe3500000 or dispatch != 0x379ff100 | ((cmp >> 16) & 15)
            or branch >> 24 != 0xea):
        return 0
    n = cmp & 255
    first = 12 + 4*n
    default = 16 + 4*(branch & 0xffffff)
    end = default+8
    if not 3 <= n <= 64 or end > min(limit,engine.CAP) or end-first < 96:
        return 0
    body = images[0][starts[0]+first:starts[0]+end]
    if len(body) != end-first or tuple(engine.words(body[-8:])) != (0xe3a00000,0xe12fff1e):
        return 0
    layout = None
    for image,k in zip(images,starts,strict=True):
        if (image[k:k+12] != head or image[k+first:k+end] != body or not unique_at(image,body,k+first)):
            return 0
        arms = [v-engine.BASE-k for v in engine.words(image[k+12:k+first])]
        if (any(p % 4 or not first <= p < default for p in arms) or
                len(set(arms)) != len(arms) or min(arms) != first or
                (layout is not None and arms != layout)):
            return 0
        layout = arms
    return end


def unique_at(image, sample, index):
    return image.find(sample)==index and image.find(sample,index+1)<0


def reordered(entries, found, images, reference, trials=None):
    """Revisit isolated reversals once. Never use a recovered entry as its own anchor."""
    base = engine.BASE
    fixed, holds = resolve(found, reference)
    text = [bytes(b[:n-base]) for b,n in zip(images,engine.TEXT_END,strict=True)]
    inventory = {int(a,16)-base:(key,int(b,16)-base+4) for key,_,a,b,*_ in entries}

    def inside(keys, size):
        return all(k >= 0 and k % 4 == 0 and k+size <= len(b) for b,k in zip(text,keys,strict=True))

    def verified(jp, pair):
        us,eu = pair
        source, _, mode = reference.entries.get(us+base, ("", "", ""))
        band = reference.interval(us+base)
        return (source == "main" and mode == "arm" and band and us+band[0] == eu
                and jp in inventory and inside((jp,us,eu),4))

    candidates = {}
    for jp,reason in holds.items():
        if reason != "order" or len(found[jp]) != 1:
            continue
        pair, (proof,spans) = next(iter(found[jp].items()))
        if trials and jp+base in trials:
            expected = tuple(base+k for k in (jp,*pair))
            require(expected == trials[jp+base][0],f"Disagrees with independent replay at {address(jp+base)}")
        if not verified(jp,pair) or "context" not in proof.methods:
            continue
        keys = (jp,*pair)
        limit = inventory[jp][1]-jp
        span = min(spans)
        if "prefix" in proof.methods and 48 <= span <= min(limit,engine.CAP) and inside(keys,span):
            shape = "prefix"
        else:
            span = same_switch(text,keys,limit)
            if not span:
                continue
            shape = "dispatch"
        candidates[jp] = (keys,shape,span)
    if not candidates:
        return {}

    # Every caller already has a reciprocal unique prefix without this callee.
    buffers = [engine.normalized(image) for image in text]
    witnesses = {jp:{} for jp in candidates}
    for c in engine.calls(entries,text[0]):
        if c.dest not in candidates or c.owner not in fixed or c.owner == c.dest:
            continue
        pair = fixed[c.owner]
        shape, spans = found[c.owner][pair]
        if ("prefix" not in shape.methods or min(spans)<48 or not verified(c.owner,pair)
                or c.site-12 < c.owner or c.site+12 > min(c.end,inventory[c.owner][1])):
            continue
        keys = candidates[c.dest][0]
        sites = tuple(k+c.site-c.owner for k in (c.owner,*pair))
        if not inside(tuple(v-12 for v in sites),24):
            continue
        windows = [b[a-12:a+12] for b,a in zip(buffers,sites)]
        if windows[0] != windows[1] or windows[0] != windows[2]:
            continue
        if any((engine.U32.unpack_from(b,a)[0] & 0x0f000000) != 0x0b000000 or
               b[a+3] >= 0xf0 or engine.call_target(b,a) != target
               for b,a,target in zip(text,sites,keys,strict=True)):
            continue
        witnesses[c.dest][c.site] = [c.xref,inventory[c.owner][0],*(address(base+x) for x in sites)]

    result = {}
    for jp,(keys,shape,span) in candidates.items():
        sites = sorted(witnesses[jp].values())
        if (len(sites)<2 or len({v[0] for v in sites}) != len(sites)
                or any(len({v[i] for v in sites})!=len(sites) for i in (2,3,4))):
            continue
        owners = {v[1] for v in sites}
        if (span<96 or shape=="dispatch") and len(owners)<2:
            continue
        if shape=="prefix":
            sample = buffers[0][jp:jp+span]
            if (sum(v not in (0,0xffffffff) and v & 0x0e000000 != 0x0a000000
                    for v in engine.words(sample)) < 4 or
                    not all(unique_at(b,sample,k) for b,k in zip(buffers,keys))):
                continue
        result[jp] = dict(previous="order",shape=shape,span=span,sites=sites)
    return result


def project(entries, found, reference, moves=None):
    pairs, holds = resolve(found, reference)
    for jp in moves or {}:
        require(holds.get(jp)=="order" and len(found[jp])==1,"Reordering cannot overwrite a pair")
        pairs[jp] = next(iter(found[jp]))
    require(not engine.collisions(pairs),"Reordered entry collides with an existing address")
    reviewed = {r["native_id"]: r for r in records(ROOT / "regional/entries.tsv")}
    roles = {r["id"]: r["preferred_name"] for r in records(STRUCTURE / "names.tsv")}
    result = []
    for key, alias, start, end, *_ in entries:
        jp = int(start, 16) - engine.BASE
        row = dict.fromkeys(table.HEADER, "")
        row.update(id=key, alias=alias, jpn=start, role=roles.get(key, ""))
        if key in reviewed:
            expected = tuple(int(reviewed[key][reg], 16) - engine.BASE for reg in ("usa", "eur"))
            require(pairs.get(jp) == expected and reviewed[key]["jpn"] == start,
                    f"Independent comparison did not recover reviewed entry {key}")
        if jp not in pairs:
            reason = ("reversed" if int(start, 16) > int(end, 16) else
                      "outside-text" if int(start, 16) >= engine.TEXT_END[0] else holds.get(jp, "no-pair"))
            row.update(grade="U", basis=reason)
        else:
            pair = pairs[jp]
            proof, lengths = found[jp][pair]
            usa, eur = (v + engine.BASE for v in pair)
            group, line, mode = reference.entries.get(usa, ("absent", "", ""))
            band = reference.interval(usa)
            checked = group == "main" and mode == "arm" and band is not None
            methods = proof.methods | ({"reorder"} if moves and jp in moves else set())
            grade = table.grade(methods, min(lengths), len(proof.owners), checked)
            row.update(usa=address(usa), eur=address(eur), grade=grade, basis="+".join(sorted(methods)),
                       prefix_usa=str(lengths[0]), prefix_eur=str(lengths[1]), callers=str(len(proof.owners)),
                       incoming_xref=str(proof.incoming or ""), outgoing_xref=str(proof.outgoing or ""),
                       jump_xref=str(proof.jump or ""), jpn_slot=address(proof.slot) if proof.slot else "",
                       dc_table=group, dc_mode=mode, dc_line=str(line), dc_eur_line=str(band[1]) if band else "",
                       dc_symbol_line=str(reference.symbols.get(usa, "")))
            if key in reviewed:
                row.update(grade="A", authority=reviewed[key]["authority"])
        result.append(row)
    return result


def build(config, dc_root):
    source = images(config)
    inputs = [source[region] for region in engine.REGIONS]
    reference = Reference(dc_root, inputs)
    entries = list(ni.lines(STRUCTURE, "inventory"))
    found = engine.match(entries, inputs)
    reach.check(source)
    extend(entries, found, inputs, reference, reach.Evidence().proposals())
    extend(entries, found, inputs, reference, resources.proposals(source))
    extend(entries, found, inputs, reference, actors.proposals(source))
    trials = entry_checks.proposals(source)
    extend(entries, found, inputs, reference, trials)
    registrations = class_directory.proposals(source)
    extend(entries, found, inputs, reference, registrations)
    systems,marks,methods = type_methods.reproduce(source)
    constructors = type_methods.proposals(systems)
    extend(entries, found, inputs, reference, constructors)
    moves = reordered(entries,found,inputs,reference,trials)
    data = project(entries, found, reference, moves)
    table.check_types(data, registrations)
    table.check_constructors(data, constructors)
    type_methods.check_replay(data,reference,systems,marks,methods)
    output = {"confirmed.md": table.confirmed(data), "named.md": table.named(data)}
    for i, name in enumerate(table.shard_names()):
        output[name] = render(table.HEADER, data[i * table.PART:(i + 1) * table.PART])
    receipt = {
        "rows": table.summary(data), "reference": dict(reference.stats),
        "reordered": {row[0]:moves[int(row[2],16)-engine.BASE] for row in entries
                      if int(row[2],16)-engine.BASE in moves},
        "sha256": {name: hashlib.sha256(value).hexdigest() for name, value in output.items()},
        "sources_sha256": ni.file_hash(table.SOURCES),
    }
    output["summary.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    return output


def viewer(cache=None):
    template = Path(__file__).with_name("entry-viewer.html.in").read_text(encoding="utf8")
    require(template.count("@@ENTRY_DATA@@") == 1, "Missing viewer placeholder")
    evidence = {r["id"]: r["authority"] for r in records(STRUCTURE / "names.tsv")}
    payload = dict(columns=table.HEADER, rows=[list(r.values()) for r in table.rows()],
                   evidence=evidence, base=f"{table.REFERENCE}/blob/{table.REVISION}/", files=table.DC_PATHS)
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).replace("<", "\\u003c")
    css,panel,code = viewer_data.render(cache)
    for placeholder,value in (("@@CSS@@",css),("@@PANEL@@",panel),("@@EXPLORER@@",code),("@@ENTRY_DATA@@",data)):
        require(template.count(placeholder)==1,"Missing "+placeholder)
        template = template.replace(placeholder,value)
    return template.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="private local.json with three stock code paths")
    parser.add_argument("--dc-root", type=Path, help="local MH4UltimateDC folder at the documented revision")
    parser.add_argument("--out", type=Path, help="write generated files in a fresh external folder")
    parser.add_argument("--combined", type=Path, help="join the checked shards into one new external TSV file")
    parser.add_argument("--html", type=Path, help="make an offline viewer in a new external HTML file")
    parser.add_argument("--db",type=Path,help="reuse a matching complete local query database for --html")
    args = parser.parse_args()
    if args.db and not args.html:
        parser.error("Use --db with --html")
    if bool(args.config) != bool(args.dc_root) or args.out and not args.config:
        parser.error("Supply both --config and --dc-root to regenerate")
    if (args.combined or args.html) and args.config:
        parser.error("Export the checked table separately from a regeneration")
    folder = table.HOME
    if args.out:
        folder = args.out.resolve()
        require(not folder.is_relative_to(ROOT.parent) and not folder.is_relative_to(args.dc_root.resolve()),
                "Use a new folder outside the checkout and the reference")
        require(not folder.exists(),"Choose a new comparison folder before regenerating")
    exports = []
    for destination,suffix in ((args.combined,".tsv"),(args.html,".html")):
        if destination:
            target = destination.resolve()
            require(target.suffix.lower()==suffix and not target.is_relative_to(ROOT.parent)
                    and not target.exists(),f"Export to a fresh external {suffix} file")
            exports.append((target,suffix))
    if args.config:
        output = build(args.config, args.dc_root)
        if args.out:
            folder.mkdir(parents=True, exist_ok=False)
            for name, payload in output.items():
                with (folder / name).open("xb") as f:
                    f.write(payload)
        for name, payload in output.items():
            require((folder / name).read_bytes() == payload, f"Comparison differs at {name}")
    result = table.check(folder)
    for target,suffix in exports:
        payload = render(table.HEADER,table.rows()) if suffix==".tsv" else viewer(args.db)
        with target.open("xb") as f:
            f.write(payload)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.exit(f"Regional comparison failed. {exc}")
