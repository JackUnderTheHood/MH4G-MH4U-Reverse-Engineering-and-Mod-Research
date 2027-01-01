"""Find consumers and detect conflicts between complete historical packages."""
import argparse
import json
import sys

from stage import ROOT, Sources, read_json, require

GP = "weapons/charge-blade/shared/ips/references.json"
GP_IDS = ("cb-fast-morph-gp", "cb-charged-double-slash-gp")
R2 = ("meadow", "feedback7", "r2v128")
PROFILES = ("qol", "p7", "modernized", *R2)
ROUTES = ("fast", "combined", "life", *PROFILES)


def hooks(region, profile):
    bank = read_json(ROOT / "catalog/hooks.json")["regions"][region]
    require(profile in R2, "Choose a documented R2 profile")
    rows = bank["meadow"]
    if profile in ("feedback7", "r2v128"):
        rows = [row for row in rows if row[0] not in bank["feedback7_remove"]] + bank["feedback7_add"]
    if profile == "r2v128":
        rows = rows + bank["r2v128_add"]
    require(len({int(row[0], 16) for row in rows}) == len(rows), "Hook collision in selected bank")
    require(len({row[2] for row in rows}) == len(rows), "Duplicate callback in selected bank")
    return sorted(rows)


def coverage(region, variant):
    item, = [x for x in read_json(ROOT / GP) if x["region"] == region and x["variant"] == variant]
    start = int(item["cave"], 16)
    spans = [(start, start + item["size"])]
    for hook in item["hooks"]:
        site = int(hook["address"], 16)
        spans.append((site, site + 4))
    return spans


def overlap(region):
    fast = coverage(region, "fast")
    combined = coverage(region, "combined")
    return [(max(a, x), min(b, y)) for a, b in fast for x, y in combined if max(a, x) < min(b, y)]


def select(region, routes):
    require(region in ("jpn", "usa", "eur"), "Select a single region")
    require(routes and all(v in ROUTES for v in routes), "Unknown package")
    require(len(set(routes)) == len(routes), "Duplicate selection")
    selected = set(routes)
    if {"fast", "combined"} <= selected:
        size = sum(b - a for a, b in overlap(region))
        raise ValueError(f"Combined already includes Fast Morph. {size} overlapping bytes in {region}.")
    require("life" not in selected or not selected & {"fast", "combined"},
            "Life v6 already merges both GPs into one cave")
    require(len(selected.intersection(PROFILES)) <= 1, "Select only one complete 3GX host for this title")
    require(not selected.intersection(PROFILES) or len(selected) == 1,
            "The integrated 3GX already owns the GP and Life sites. Remove the historical IPS first.")
    return {"region": region, "package": routes[0],
            "range_overlap_bytes": sum(b - a for a, b in overlap(region))}


def graph():
    registry = read_json(ROOT / "catalog/modules.json")
    labels = {m["id"]: set(m["dependencies"]) for m in registry["modules"] + registry["support"]}
    stages = read_json(ROOT / "catalog/stages.json")
    for label, entry in stages["stages"].items():
        items = set(entry["sources"].values()) | set(stages["common"].values())
        items.update(part for key in tuple(items) if key in stages["sources"]
                     for part in stages["sources"][key].get("parts", {}).values())
        owners = {stages["sources"][key]["owner"] for key in items if key in stages["sources"]}
        if "cb-gp-shared" in owners:
            owners.update(GP_IDS)
        labels["stage/" + label] = owners
    for release in read_json(ROOT / "catalog/releases.json")["releases"]:
        labels["release/" + release["id"]] = set(release["components"])
    labels["release/life-v6"].add("release/gp-combined")
    labels["release/life-v61"].add("release/gp-combined")
    for key, entry in read_json(ROOT / "catalog/kits.json")["kits"].items():
        family, region = entry["family"], entry["region"]
        active = "modernized" if family == "modern13" else family
        if active == "life":
            labels["kit/" + key] = {"release/life-v6"}
        else:
            multi = region == "all" or (active in R2 and entry["platform"] != "luma")
            regions = ("jpn", "usa", "eur") if multi else (region,)
            deps = {"stage/" + active + "-" + r for r in regions}
            if active in R2:
                # The JPN driver supplies the external symbol contract for all final links.
                deps.add("stage/" + active + "-jpn")
            labels["kit/" + key] = deps
    done = set()

    def visit(key, trail):
        require(key in labels, f"Missing dependency {key}")
        require(key not in trail, f"Dependency cycle at {key}")
        if key in done:
            return
        for dep in labels[key]:
            visit(dep, trail | {key})
        done.add(key)

    for key in labels:
        visit(key, set())
    return {k: sorted(v) for k, v in sorted(labels.items())}


def affected(labels, changed):
    require(set(changed) <= labels.keys(), "Unknown module or stage")
    impacted = set(changed)
    while True:
        new = {k for k, deps in labels.items() if impacted.intersection(deps)} - impacted
        if not new:
            return sorted(impacted)
        impacted.update(new)


def path_consumers(path):
    """Use the actual delta parents to narrow a change to the affected stages."""
    book = Sources().index
    if path in {"equipment/layered-equipment/tools/full_pinyin.py",
                "equipment/layered-equipment/tools/pinyin-rules.json"}:
        return sorted("stage/" + k for k, v in book["stages"].items() if "generated" in v)
    keys = {key for key, row in book["sources"].items() if row["path"] == path}
    require(keys, "Choose a registered source path, or use --component for other files")
    while True:
        more = {k for k, x in book["sources"].items()
                if x.get("base") in keys or keys.intersection(x.get("parts", {}).values())} - keys
        if not more:
            break
        keys.update(more)
    return sorted("stage/" + k for k, row in book["stages"].items()
                  if keys.intersection(row["sources"].values()) or keys.intersection(book["common"].values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--select", choices=ROUTES, nargs="+", help="Check complete packages for one title")
    mode.add_argument("--component")
    mode.add_argument("--path", help="Repository-relative registered source or delta")
    mode.add_argument("--graph", action="store_true")
    mode.add_argument("--hooks", choices=R2)
    parser.add_argument("--region", choices=("jpn", "usa", "eur"))
    args = parser.parse_args()
    if args.select or args.hooks:
        require(args.region, "Choose --region for this check")
        result = select(args.region, args.select) if args.select else hooks(args.region, args.hooks)
    elif args.graph:
        result = graph()
    else:
        changed = [args.component] if args.component else path_consumers(args.path)
        result = {"recheck": affected(graph(), changed)}
        if args.component:
            result["callback_counts"] = {
                r: sum(1 for row in hooks(r, "meadow") if row[4] == args.component)
                for r in ("jpn", "usa", "eur")}
            result["r2_callback_counts"] = {
                profile: {r: sum(row[4] == args.component for row in hooks(r, profile))
                          for r in ("jpn", "usa", "eur")} for profile in R2}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(f"impact: {exc}")
