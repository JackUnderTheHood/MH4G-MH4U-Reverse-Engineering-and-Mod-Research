"""Supplement the historical graph with independent paths and report mentions."""
from __future__ import annotations

import flow_review
import native_index as ni
import path_review as paths
import stock_flow
import regional_evidence
from native_index import require, records, STRUCTURE

SQL = """
CREATE TABLE transfer_review(xref INTEGER PRIMARY KEY, finding TEXT, mode TEXT, target INTEGER,
    alternative INTEGER, entry TEXT, alternative_entry TEXT, origin TEXT, rule TEXT, note TEXT);
CREATE TABLE path_change(xref INTEGER UNIQUE, src TEXT, site INTEGER PRIMARY KEY, original_target INTEGER,
    prior TEXT, relation TEXT, result TEXT, mode TEXT, target INTEGER, target_mode TEXT, entry TEXT, note TEXT);
CREATE INDEX path_in ON path_change(entry, target);
CREATE INDEX path_out ON path_change(src, site);
CREATE TABLE register_call(src TEXT, site INTEGER PRIMARY KEY, mode TEXT, reg TEXT, loader INTEGER,
    base TEXT, displacement INTEGER, source_load INTEGER, pointer_base TEXT);
CREATE INDEX register_src ON register_call(src);
CREATE TABLE inter_range_jump(src TEXT, site INTEGER PRIMARY KEY, mode TEXT, target INTEGER,
    target_mode TEXT, entry TEXT, previous TEXT);
CREATE INDEX jump_from ON inter_range_jump(src);
CREATE INDEX jump_to ON inter_range_jump(entry);
CREATE TABLE dispatch(src TEXT, site INTEGER PRIMARY KEY, reg TEXT, form TEXT, cases INTEGER, distinct_targets INTEGER);
CREATE INDEX dispatch_src ON dispatch(src);
CREATE TABLE arm_case(site INTEGER, selector INTEGER, target INTEGER, PRIMARY KEY(site,selector)) WITHOUT ROWID;
CREATE INDEX dispatch_dst ON arm_case(target);
CREATE TABLE symbol_mention(native_id TEXT, prefix TEXT, report TEXT,
    PRIMARY KEY(native_id,prefix,report)) WITHOUT ROWID;
CREATE INDEX mention_report ON symbol_mention(report);
CREATE VIEW text_call_site AS SELECT * FROM call_site WHERE site>=0x00100000 AND site<0x00DCDCD4;
CREATE VIEW path_call AS
    SELECT c.xref,c.src,c.site,c.target,c.dst,c.relation,'unchanged call' AS outcome,c.encoding
    FROM text_call_site c LEFT JOIN path_change p USING(site) WHERE p.site IS NULL
    UNION ALL
    SELECT xref,src,site,target,entry,coalesce(relation,'direct'),result,
           CASE mode WHEN 'Thumb' THEN 'T32' ELSE 'A32' END
    FROM path_change WHERE result IN ('extra','recovered','changed target','changed mode');
"""


def num(val):
    return int(val, 0) if val else None


def install(db):
    db.executescript(SQL)
    stock_flow.install(db)
    regional_evidence.install(db)
    db.executemany("INSERT INTO transfer_review VALUES (?,?,?,?,?,?,?,?,?,?)", (
        (int(r["xref"]), r["finding"], r["mode"] or None, num(r["target"]), num(r["alternative"]),
         r["entry"] or None, r["alternative_entry"] or None, r["origin"] or None, r["rule"], flow_review.RULES[r["rule"]])
        for r in records(flow_review.PATH)))
    db.executemany("INSERT INTO path_change VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (
        (num(r["xref"]), r["source"] or None, num(r["site"]), num(r["recorded_target"]), r["prior"] or None,
         r["relation"] or None, r["result"], r["mode"] or None, num(r["target"]), r["target_mode"] or None,
         r["entry"] or None, paths.LIMITS[r["result"]])
        for r in records(paths.FOLDER / "changes.tsv")))
    db.executemany("INSERT INTO register_call VALUES (?,?,?,?,?,?,?,?,?)", (
        (r["source"] or None, num(r["site"]), r["mode"], r["register"], num(r["loader"]), r["base"] or None,
         num(r["displacement"]), num(r["source_load"]), r["pointer_base"] or None) for r in paths.shards("register")))
    db.executemany("INSERT INTO inter_range_jump VALUES (?,?,?,?,?,?,?)", (
        (r["source"], num(r["site"]), r["mode"], num(r["target"]), r["target_mode"], r["entry"], r["previous"])
        for r in paths.shards("jumps")))
    for r in paths.shards("dispatch"):
        pc = num(r["site"])
        db.execute("INSERT INTO dispatch VALUES (?,?,?,?,?,?)",
                   (r["source"] or None, pc, r["index"], r["form"], int(r["cases"]), int(r["distinct"])))
        db.executemany("INSERT INTO arm_case VALUES (?,?,?)",
                       ((pc, i, num(dest)) for i, dest in enumerate(r["destinations"].split(";"))))
    db.executemany("INSERT INTO symbol_mention VALUES (?,?,?)", (
        (r["native_id"], r["prefix"], key) for r in records(STRUCTURE / "symbol-mentions.tsv")
        for key in r["reports"].split(";")))


def verify(db):
    regional_evidence.verify(db)
    for table, size in (("path_call", 199151), ("transfer_review", 434), ("register_call", 12396),
                        ("text_call_site", 197341), ("inter_range_jump", 15762), ("dispatch", 3380),
                        ("symbol_mention", 20642)):
        require(db.execute("SELECT count(*) FROM " + table).fetchone()[0] == size, f"Incorrect {table}")
    for sql in (
        "SELECT 1 FROM symbol_mention s LEFT JOIN record r ON s.report=r.id LEFT JOIN native n ON n.id=s.native_id "
        "WHERE n.id IS NULL OR r.kind IS NOT 'report' OR s.prefix NOT IN ('FUN','SUB') LIMIT 1",
        "SELECT 1 FROM path_call c LEFT JOIN native n ON c.target=n.start WHERE c.dst IS NOT n.id LIMIT 1",
        "SELECT 1 FROM path_call GROUP BY site HAVING count(*)>1 LIMIT 1",
        "SELECT 1 FROM path_change p LEFT JOIN xref x USING(xref) WHERE p.xref IS NOT NULL AND "
        "(x.site IS NOT p.site OR x.target IS NOT p.original_target OR x.outcome IS NOT p.prior) LIMIT 1",
        "SELECT 1 FROM dispatch d LEFT JOIN arm_case c USING(site) GROUP BY d.site "
        "HAVING count(c.target)!=d.cases OR count(DISTINCT c.target)!=d.distinct_targets LIMIT 1",
    ):
        require(db.execute(sql).fetchone() is None, "Inconsistent path or report evidence")


def review(db, item):
    """Attach alternate readings beside, never over, the historical address."""
    for table, tag in (("transfer_review", "review"), ("path_change", "path")):
        result = db.execute(f"SELECT * FROM {table} WHERE xref=?", (item["xref"],)).fetchone()
        if result:
            data = {k: v for k, v in dict(result).items() if v is not None}
            for name in ("target", "alternative", "site", "original_target"):
                if name in data:
                    data[name] = ni.address(data[name])
            item[tag] = data
