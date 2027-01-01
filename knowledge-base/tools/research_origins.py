"""Trace each study, structural shard and projected table without publishing local filenames."""
from collections import defaultdict
import json

import atlas as at
import function_table
import native_index as ni
from native_index import ROOT, STRUCTURE, file_hash, require


def rows(w):
    result = defaultdict(list)

    def put(path, group, project, tag, sha):
        name = "knowledge-base/" + path
        require(at.HASH.fullmatch(sha) and (ROOT / path).is_file(), f"Missing origin input for {name}")
        line = ["knowledge-base", project, tag, sha, group]
        if line not in result[name]:
            result[name].append(line)

    by_doc = defaultdict(set)
    for key, ref, kind in w.edges:
        if kind in ("cites", "source") and w.items[ref].kind == "source" and w.items[key].kind != "queue":
            by_doc[w.items[key].path].add(ref)
    for doc, keys in sorted(by_doc.items()):
        for key in sorted(keys):
            src = w.items[key].values
            put(doc, "kb-studies", src["project"], "study/" + key, src["sha256"])
    for name in sorted(at.SERIES):
        for path, registry in (("research/" + name + "/findings.tsv", "research/" + name + "/sources.tsv"),
                               ("validation/methods/" + name + ".tsv", "research/" + name + "/findings.tsv")):
            put(path, "kb-studies", "checkout", "knowledge-base/" + registry, file_hash(ROOT / registry))
    for r in at.strict(ROOT / "data-tables" / "registry.tsv"):
        for dest in ["registry.tsv", *at.many(r["files"])]:
            put("data-tables/" + dest, "kb-tables", "knowledge", "table/" + r["id"], r["source_sha256"])
    projects = {"database": "life", "listing": "jpn-listing", "historical": "knowledge", "tsv": "knowledge"}
    for group in ("inventory", "references", "calls"):
        for file in sorted((STRUCTURE / group).glob("*.tsv")):
            origins = ("database", "historical", "tsv") if group == "inventory" else ("database",)
            for kind in origins:
                put(file.relative_to(ROOT).as_posix(), "kb-structure", projects[kind], "census/" + kind,
                    ni.INPUTS[kind][1])
    for dest in ("functions/listing-coverage.tsv", "functions/listing-review.json"):
        for kind in ("database", "listing"):
            put(dest, "kb-structure", projects[kind], "census/" + kind, ni.INPUTS[kind][1])
    for kind in sorted(ni.INPUTS):
        put("functions/structure.json", "kb-structure", projects[kind], "census/" + kind, ni.INPUTS[kind][1])
    for path, key in (
        ("functions/research.tsv", "functions/names.tsv"),
        ("functions/contracts.tsv", "indexes/functions.tsv"),
        ("functions/research.tsv", "functions/associations.tsv"),
        ("functions/transfer-exceptions.tsv", "functions/transfer-check.json"),
        ("fields/relationships.tsv", "fields/access.tsv"),
        ("data-tables/repairs.tsv", "data-tables/registry.tsv"),
        ("regional/entries.tsv", "functions/research.tsv"),
        ("functions/associations.tsv", "indexes/functions.tsv"),
        ("objects/layouts.tsv", "indexes/objects.tsv"),
        ("fields/access.tsv", "indexes/fields.tsv"),
        ("evidence/origins.tsv", "indexes/evidence.tsv"),
        ("regional/hook-map.tsv", "regional/study-builds.tsv"),
        ("regional/methods.tsv", "indexes/regional.tsv"),
    ):
        put(path, "kb-regional" if path.startswith("regional/") else "kb-studies",
            "checkout", "knowledge-base/" + key, file_hash(ROOT / key))
    for path, kind, attr in (("objects/extents.tsv", "extent", "authority"),
                             ("research/qol/stages.tsv", "stage", "findings")):
        dirs = {w.items[k].path.rsplit("/", 1)[0] for v in w.items.values() if v.kind == kind
                for k in at.many(v.values[attr])}
        for folder in sorted(dirs):
            ref = folder + "/findings.tsv"
            put(path, "kb-studies", "checkout", "knowledge-base/" + ref, file_hash(ROOT / ref))
    def connect(path, refs):
        links = set()
        for ref in refs:
            item = w.items[ref]
            if item.kind in at.ROLES and item.path.startswith("research/"):
                links.add(item.path.rsplit("/", 1)[0] + "/findings.tsv")
            else:
                links.add(item.path)
        for linked in sorted(links):
            if linked != path:
                put(path, "kb-studies", "checkout", "knowledge-base/" + linked, file_hash(ROOT / linked))

    for path, field in (("functions/names.tsv", "authority"), ("functions/name-review.tsv", "records"),
                        ("objects/groups.tsv", "members"), ("objects/relationships.tsv", "basis"),
                        ("regional/offsets.tsv", "records"), ("validation/platforms.tsv", "record"),
                        ("research/corrections.tsv", "revision")):
        connect(path, (k for row in at.strict(ROOT / path) for k in at.many(row[field])))
    for path in ("research/connections.tsv", "fields/study-access.tsv", "fields/relationships.tsv"):
        cols = ("source", "target") if path.startswith("research/") else ("field", "record")
        connect(path, (row[col] for row in at.strict(ROOT / path) for col in cols))
    put("functions/legacy-links.tsv", "kb-structure", "knowledge", "census/historical", ni.INPUTS["historical"][1])
    jpn = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))["jpn"]
    for path in ("functions/transfer-check.json", "functions/queue.tsv"):
        put(path, "kb-structure", "life", "census/database", ni.INPUTS["database"][1])
        put(path, "kb-structure", "jpn-image", "census/jpn", jpn["code_sha256"])
    for row in at.strict(ROOT / "regional/study-builds.tsv"):
        source = {"Q22": "qol", "Outfits": "layered"}[row["group"]]
        location = "/".join(("ports", row["group"], row["platform"], row["region"]))
        put("regional/study-builds.tsv", "kb-regional", source, location, row["sites_sha256"])
    for row in at.strict(ROOT / "regional/packages-128.tsv"):
        put("regional/packages-128.tsv", "kb-regional", "valor", "ports/release/" + row["platform"],
            row["manifest_sha256"])
        put("regional/packages-128.tsv", "kb-regional", "valor",
            "/".join(("ports", "package", row["platform"], row["region"])), row["package_sha256"])
    put("regional/hook-map.tsv", "kb-regional", "checkout", "catalog/hooks.json",
        file_hash(ROOT.parent / "catalog/hooks.json"))
    folder = "regional/cross-reference/"
    meta = function_table.sources()
    for name, digest in sorted(meta["files"].items()):
        put(folder + "sources.json", "kb-regional", "MH4UltimateDC", meta["revision"] + "/" + name, digest)
    for region, profile in sorted(meta["profiles"].items()):
        put(folder + "sources.json", "kb-regional", region + "-image", "census/" + region, profile["sha256"])
    for name in (*function_table.shard_names(), "summary.json", "confirmed.md", "named.md"):
        inputs = [folder + "sources.json", "regional/entries.tsv", "functions/names.tsv",
                  "functions/structure.json", "functions/transfer-exceptions.tsv",
                  "tools/entry_match.py", "tools/compare_entries.py", "tools/function_table.py",
                  "tools/class_directory.py", "tools/class_runtime.py",
                  "objects/startup-slots.tsv", "objects/type-descriptors.tsv",
                  "tools/system_construction.py", "tools/type_methods.py", "objects/type-accessors.tsv",
                  "objects/system-creation.tsv", "objects/system-writes.tsv", "regional/type-peers.tsv"]
        for source in inputs:
            put(folder + name, "kb-regional", "checkout", "knowledge-base/" + source, file_hash(ROOT / source))
    def dependency(path, *inputs):
        """A local digest identifies a generator, test or evidence table. It gives no independent vote."""
        group = ("kb-regional" if path.startswith("regional/") else
                 "kb-structure" if path.startswith("functions/") else
                 "kb-tables" if path.startswith("data-tables/") else "kb-studies")
        for source in inputs:
            require(source != path, f"Self reference in {path}")
            put(path, group, "checkout", "knowledge-base/" + source, file_hash(ROOT / source))

    def group(path, inputs):
        for p in sorted(ROOT.glob(path)):
            if p.is_file():
                dependency(p.relative_to(ROOT).as_posix(), *inputs)

    for name in sorted(at.SERIES):
        base = "research/" + name + "/"
        for record in at.strict(ROOT / base / "sources.tsv"):
            put(base + "sources.tsv", "kb-studies", record["project"], "study/" + record["id"],
                record["sha256"])
        if (ROOT / base / "related.tsv").is_file():
            connect(base + "related.tsv", (row[k] for row in at.strict(ROOT / base / "related.tsv")
                                            for k in ("record", "reference")))
        if (ROOT / base / "README.md").is_file():
            dependency(base + "README.md", base + "findings.tsv", base + "sources.tsv")

    # The original citations remain on a revised page. Connect later evidence separately.
    revisions = {
        "appearance/findings.tsv": "preview",
        "damage/findings.tsv": "contacts projectiles digits",
        "damage/damage-arithmetic.md": "contacts",
        "damage/native-cro.md": "ammo_hud item_grid weapon_hud",
        "damage/plugin-rendering.md": "digits",
        "damage/source-recognition.md": "projectiles",
        "display/findings.tsv": "preview field_checks",
        "display/native.md": "field_checks",
        "display/menus.md": "field_checks",
        "display/type.md": "field_checks",
        "maps/placements.md": "field_checks",
        "display/projection.md": "preview",
        "guard/findings.tsv": "eligibility movement curves",
        "guard/aed-recovery.md": "curves",
        "guard/guard-contact.md": "eligibility movement",
        "life/findings.tsv": "timing contacts bursts ordnance",
        "life/damage.md": "contacts",
        "life/native.md": "timing",
        "life/phials.md": "bursts discharge",
        "life/weapons.md": "ordnance",
        "maps/findings.tsv": "quests",
        "maps/runtime.md": "quests",
        "monsters/findings.tsv": "partners",
        "monsters/objects-lifecycle.md": "partners",
        "monsters/scripts-actions.md": "programs selection",
        "monsters/target-selection.md": "scores selection",
        "qol/findings.tsv": "partners rewards field_checks",
        "qol/03-item-flow.md": "battle_hud cue_events movement recipes weapon_hud wystone_init",
        "qol/04-sharpness.md": "battle_hud sharpness_hud",
        "qol/07-guild-quests.md": "extensions",
        "renderer/findings.tsv": "letters typeset registry drawing",
        "renderer/glyph-shader.md": "drawing typeset",
        "renderer/hud-ownership.md": "registry typeset",
        "renderer/producer-consumer.md": "drawing",
        "resources/animation.md": "file-types",
        "resources/localization.md": "file-types",
        "ring/audio.md": "actor_audio audio_publish cue_events sound",
        "ring/request.md": "owners",
        "valor/dispatch.md": "buttons motion",
        "valor/findings.tsv": "buttons motion",
        "type_catalog/regional.md": "frame_dispatch item_grid quests",
        "type_catalog/findings.tsv": "frame_dispatch item_grid",
        "class_factory/methods.md": "quests",
    }
    for document, series in revisions.items():
        dependency("research/" + document, *["research/" + s + "/findings.tsv" for s in series.split()])
    dependency("research/renderer/producer-consumer.md", "tools/draw_probes.py")
    dependency("objects/startup-slots.tsv","tools/class_runtime.py","tools/class_directory.py",
               "tools/replay_native.py","regional/cross-reference/sources.json")
    dependency("objects/type-descriptors.tsv","objects/startup-slots.tsv","tools/class_directory.py",
               "tools/class_runtime.py","tools/resource_types.py","formats/catalog.tsv","formats/dispatch.tsv")
    for table in ("objects/system-creation.tsv","objects/system-writes.tsv"):
        dependency(table,"tools/system_construction.py","tools/type_methods.py",
                   "objects/type-descriptors.tsv","tools/class_runtime.py","tools/resource_types.py")
    dependency("objects/type-accessors.tsv","tools/type_methods.py","formats/dispatch.tsv",
               "objects/type-descriptors.tsv","objects/system-creation.tsv","tools/replay_native.py")
    dependency("regional/type-peers.tsv","tools/type_methods.py","objects/type-accessors.tsv",
               "objects/type-descriptors.tsv","regional/cross-reference/sources.json")
    dependency("research/system_instances/managers.md","research/monsters/findings.tsv",
               "research/maps/findings.tsv","research/qol/findings.tsv")
    dependency("research/subjects.tsv", "tools/sheets.py", "tools/atlas.py")
    dependency("validation/coverage.json", "tools/derive.py", "tools/atlas.py", "tools/sheets.py")
    dependency("data-tables/review.tsv", "data-tables/registry.tsv", "tools/table_links.py",
               "research/reviews/findings.tsv")
    for name in ("native-replay", "regional-probes"):
        dependency("validation/" + name + ".json",
                   "tools/" + {"native-replay":"replay_native", "regional-probes":"regional_probes"}[name] + ".py")
    for name in ("stock-audit.json", "stock-differences.tsv"):
        dependency("functions/" + name, "tools/stock_audit.py", "functions/structure.json")
        put("functions/" + name, "kb-structure", "jpn-image", "census/jpn", jpn["code_sha256"])
    dependency("functions/flow-review.tsv", "tools/flow_review.py", "functions/transfer-exceptions.tsv",
               "functions/stock-differences.tsv")
    dependency("functions/symbol-mentions.tsv", "tools/extra_graph.py",
               *[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"research/records").glob("*.tsv"))])
    group("functions/paths/*", ("tools/stock_flow.py", "tools/path_review.py", "functions/stock-audit.json"))
    for path in sorted((ROOT / "fields").glob("*.tsv")):
        if path.name.endswith("-values.tsv") or path.name in ("values.tsv", "widths.tsv"):
            connect("fields/" + path.name, (row["field"] for row in at.strict(path)))
    for name in ("widths", "width-questions"):
        path = "fields/" + name + ".tsv"
        connect(path, (row[key] for row in at.strict(ROOT / path) for key in ("field", "corroboration")))
    for name, cols in (("objects/recheck.tsv", ("example",)), ("fields/views.tsv", ("source", "target"))):
        connect(name, (row[k] for row in at.strict(ROOT / name) for k in cols))
    dependency("objects/hunter-replay.tsv", "tools/actor_probes.py", "research/hunters/findings.tsv")
    dependency("objects/registry.tsv", "tools/structure_index.py", "objects/extents.tsv",
               "objects/recheck.tsv", "objects/relationships.tsv")
    group("fields/registry/*", ("tools/structure_index.py", "objects/registry.tsv", "fields/study-access.tsv",
                               "fields/relationships.tsv", "fields/widths.tsv", "fields/width-questions.tsv", "fields/values.tsv", "fields/views.tsv"))
    for path in sorted((ROOT / "fields").glob("*-values.tsv")):
        dependency("fields/registry/summary.json", "fields/" + path.name)
    dependency("development/cases.tsv", "tools/case_index.py")
    dependency("development/links.tsv", "tools/case_index.py", "development/cases.tsv", "regional/release-hooks.tsv")
    connect("development/links.tsv", (row["target"] for row in at.strict(ROOT/"development/links.tsv")
                                      if row["relation"] == "record"))
    dependency("development/README.md", "development/links.tsv", "tools/route_select.py", "tools/route_report.py")

    for name in sorted((ROOT / "regional/structure").glob("*")):
        path = name.relative_to(ROOT).as_posix()
        region = name.name[:3]
        dependency(path, "tools/stock_flow.py", "tools/regional_paths.py")
        put(path, "kb-regional", region + "-image", "census/" + region, meta["profiles"][region]["sha256"])
    for extension in ("tsv", "json"):
        group("regional/reach/*." + extension, ("tools/regional_paths.py", "tools/regional_blocks.py",
                                               "tools/regional_evidence.py", "regional/cross-reference/sources.json"))
    dependency("regional/experiments.tsv", "tools/entry_checks.py", "tools/bounded_cpu.py",
               *["tools/" + n + "_probes.py" for n in sorted({r["case"] for r in at.strict(ROOT/"regional/experiments.tsv")})])
    dependency("regional/entries.tsv", "regional/experiments.tsv", "tools/derive.py")
    dependency("regional/named-review.tsv", "regional/cross-reference/summary.json", "regional/reach/totals.json",
               "tools/regional_evidence.py", "regional/entries.tsv")
    dependency("regional/replay.tsv", "tools/replay_native.py", "tools/regional_probes.py")
    dependency("regional/symbols.tsv", "indexes/functions.tsv", "indexes/regional.tsv")
    dependency("regional/display-controls.tsv", "tools/stereo_probes.py", "research/screens/findings.tsv")
    for method in ("families", "methods"):
        dependency("regional/enemy-" + method + ".tsv", "tools/family_probes.py", "research/families/findings.tsv")
    for name in ("release-hooks.tsv", "release-paths.tsv"):
        dependency("regional/" + name, "tools/regional_paths.py", "tools/verify_ports.py", "regional/packages-128.tsv")
        put("regional/" + name, "kb-regional", "checkout", "catalog/hooks.json",
            file_hash(ROOT.parent / "catalog/hooks.json"))
    for name in ("startup.json", "startup-cases.tsv", "startup-effects.tsv"):
        dependency("regional/" + name, "tools/startup_check.py", "tools/startup_model.py",
                   "tools/startup_policy.py", "tools/startup_tables.py", "regional/release-hooks.tsv")
    for item in ("terrain", "retreat"):
        dependency("regional/" + item + "-policy." + ("tsv" if item == "terrain" else "json"),
                   "tools/" + item + "_policy.py", "regional/packages-128.tsv")
    for name in (*function_table.shard_names(), "summary.json", "confirmed.md", "named.md"):
        dependency(folder + name, "regional/reach/totals.json", "regional/experiments.tsv",
                   "tools/regional_evidence.py")

    formats = {
        "catalog.tsv dispatch.tsv": "resource_types",
        "checks.tsv inputs.tsv totals.tsv": "resource_survey",
        "helpers.tsv helper-runs.tsv": "resource_helpers",
        "release.tsv streams.tsv": "resource_streams",
        "roles.tsv runs.tsv native.tsv": "resource_evidence",
        "enemy-codes.tsv enemy-programs.tsv enemy-summary.json": "enemy_scripts",
        "enemy-keys.tsv enemy-parameters.json enemy-parameters.tsv": "enemy_parameters",
        "enemy-routes.json enemy-routes.tsv": "enemy_routes",
        "enemy-damage.json": "enemy_damage",
        "enemy-health.json": "enemy_health",
        "enemy-effects.tsv": "mef_links enemy_parameters",
        "motion-effects.json": "mef_members mef_links",
        "font-coverage.tsv": "font_members",
        "layout-members.json": "layout_members",
        "layout-sampling.json": "layout_sampling panel_links timeline_probes",
        "motion-curves.json": "motion_curves curves_probes layout_members",
        "particle-colors.json": "particle_colors particles_probes keyframes_probes effect_lists",
        "gp-envelopes.json": "gp_envelope gp_package envelopes_probes lighting_probes mount_probes resource_streams",
        "transform-keys.json": "transform_keys keyframes_probes coordinates_probes effect_lists",
        "texture-spans.json": "texture_spans textures_probes upload_probes layout_members",
        "effect-coordinates.json": "effect_coordinates coordinates_probes effect_lists",
        "layout-animation.json": "panel_links layout_members panel_probes",
        "arena-layouts.json": "arena_layouts panel_probes layout_chain",
        "layout-capacity.json": "layout_chain layout_members hudpool_probes",
        "effect-lists.json": "effect_lists",
        "effect-populations.json": "effect_population",
        "generator-classes.tsv": "generator_probes",
        "contact-routing.tsv": "contact_rules",
        "placement-vectors.tsv placement-totals.json": "placement_members",
        "quest-placements.tsv quest-groups.tsv": "quest_members",
        "retreat-routes.tsv": "retreat_policy enemy_scripts",
        "sound-curves.json": "sound_curves cue_events_probes resource_survey resource_streams",
        "sound-links.tsv": "sound_members",
        "sound-selection.tsv": "sound_matrix",
        "example.json": "guild_quests character_journal",
        "terrain.tsv": "check_vft",
        "replays.tsv extensions.tsv": "mod_formats guild_quests character_journal check_vft",
    }
    for names, tools in formats.items():
        for name in names.split():
            dependency("formats/" + name, *["tools/" + item + ".py" for item in tools.split()])
    connect("formats/native.tsv", (r["record"] for r in at.strict(ROOT / "formats/native.tsv")))
    require(all("knowledge-base/formats/" + p.name in result for p in (ROOT / "formats").iterdir()
                if p.suffix in (".json", ".tsv")), "Unmapped format data")
    return dict(sorted(result.items()))


def check(w):
    from runpy import run_path
    read_book = run_path(str(ROOT.parent / "tools/import_book.py"))["read_book"]
    book = read_book(ROOT.parent / "catalog")["files"]
    imported = {k: v for k, v in book.items() if any(x[4] in {"kb-studies", "kb-structure", "kb-tables", "kb-regional"}
                                                    for x in v)}
    require(imported == rows(w), "Research source references changed. Review catalog/imports.json.")
