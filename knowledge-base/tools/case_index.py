"""Curated navigation between cases, claims, callbacks and the places that contain them."""

import re
from collections import Counter
from pathlib import PurePosixPath

from journey_sql import insert
from native_index import ROOT, records, require

FOLDER = ROOT/"development"
CASES = ("id title aliases components systems mechanic problem cause change verification limits outcome").split()
LINKS = "case_id relation target".split()
PATHS = ("implementation","verification","guide")
ROUTES = {"record","stage","hook","asset","input","format","extension",*PATHS}
REQUIRED = ("gp-ring valor guard arts effects damage shot-45 layered equipment-audio outfits guild pinyin "
            "moving-items sharpness flatten aggro retreat regional-resources luma").split()


def tables():
    cases = list(records(FOLDER/"cases.tsv"))
    links = list(records(FOLDER/"links.tsv"))
    ids = {r["id"] for r in cases}
    require(len(ids)==len(cases) and all("case."+k in ids for k in REQUIRED),"Missing or repeated case")
    for r in cases:
        require(list(r)==CASES and all(r.values()) and re.fullmatch(r"case\.[a-z0-9-]+",r["id"]) and
                r["outcome"] in {"open","partial","resolved"},"Invalid case "+r["id"])
    seen = set()
    groups = set()
    stages = Counter()
    base = ROOT.parent
    for row in links:
        key = tuple(row.values())
        case,kind,target = key
        require(list(row)==LINKS and case in ids and kind in ROUTES and target and key not in seen,
                "Unexpected case link "+str(key))
        seen.add(key)
        groups.add((case,kind))
        if kind=="stage":
            stages[target] += 1
        if kind in PATHS:
            path = PurePosixPath(target)
            require(not path.is_absolute() and ".." not in path.parts and "\\" not in target and ":" not in target
                    and (base/path).resolve().is_relative_to(base) and (base/path).is_file(),"Missing "+target)
    require(stages==Counter(f"Q{i}" for i in range(1,26)),"Incomplete stage routes")
    require(all((k,relation) in groups for k in ids for relation in ("record","implementation","verification")),
            "A case lacks a record, implementation or check")
    return cases,links


def install(db):
    cases,links = tables()
    insert(db,"development_case",cases," ".join(CASES),primary="id")
    insert(db,"case_link",links," ".join(LINKS),primary="case_id,relation,target")
    db.execute("CREATE TABLE case_tag(case_id TEXT,axis TEXT,value TEXT,PRIMARY KEY(case_id,axis,value)) WITHOUT ROWID")
    db.executemany("INSERT INTO case_tag VALUES (?,?,?)",
                   ((r["id"],axis,val) for r in cases for key,axis in (("components","component"),("systems","system"))
                    for val in r[key].split(";")))
    db.executescript("""
    CREATE INDEX route_back ON case_link(relation,target,case_id);
    CREATE INDEX route_tag ON case_tag(axis,value);
    CREATE VIEW case_hook AS
        SELECT a.case_id,r.* FROM case_link a JOIN release_location r ON a.target=r.owner
        WHERE a.relation='hook';
    CREATE VIEW case_resource AS
        SELECT a.case_id,a.target,b.* FROM case_link a JOIN resource_reader b ON
        (a.target=b.suffix COLLATE NOCASE OR a.target=b.signature COLLATE NOCASE
         OR a.target=b.class_name COLLATE NOCASE) WHERE a.relation='format';
    CREATE VIEW issue_revision AS
        SELECT c.dst AS earlier,b.title AS assumption,c.kind AS decision,c.src AS revision,
               n.title,n.grade,n.path,n.details
        FROM relation c JOIN record b ON c.dst=b.id JOIN record n ON c.src=n.id
        WHERE b.kind='former' AND c.kind IN ('rejects','clarifies','corrects','replaces');
    CREATE TABLE case_record(case_id TEXT,record TEXT,basis TEXT,via TEXT,
        PRIMARY KEY(case_id,record,basis,via)) WITHOUT ROWID;
    INSERT INTO case_record
        SELECT case_id,target,'cited',target FROM case_link WHERE relation='record'
        UNION SELECT case_id,authority,'released hook',owner FROM case_hook
        UNION SELECT a.case_id,r.earlier,r.decision,r.revision
          FROM case_link a JOIN issue_revision r ON r.revision=a.target WHERE a.relation='record'
        UNION SELECT a.case_id,e.dst,'source',e.src FROM case_link a JOIN relation e ON e.src=a.target
          WHERE a.relation='record' AND e.kind='source'
        UNION SELECT a.case_id,e.dst,'study',e.src FROM case_link a JOIN relation e ON e.src=a.target
          WHERE a.relation='record' AND e.kind='study'
        UNION SELECT a.case_id,u.record,'field '||u.relation,u.id
          FROM case_link a JOIN field_use u ON u.id=a.target WHERE a.relation='record'
        UNION SELECT a.case_id,f.record,'field for '||u.relation,u.record FROM case_link a
          JOIN field_use u ON u.record=a.target JOIN field_card f ON f.id=u.id WHERE a.relation='record'
        UNION SELECT a.case_id,e.evidence,'extension',e.layout FROM case_link a
          JOIN extension_field e ON e.layout=a.target WHERE a.relation='extension';
    CREATE INDEX by_evidence ON case_record(record,case_id);
    CREATE TABLE case_native AS
        SELECT DISTINCT b.case_id,p.native_id,b.record,b.basis,b.via,p.role,p.position,p.address
        FROM case_record b JOIN placement p ON p.id=b.record
        WHERE p.native_id IS NOT NULL AND p.region='jpn'
          AND b.basis NOT IN ('study','source');
    CREATE INDEX native_route ON case_native(native_id,case_id);
    CREATE INDEX route_native ON case_native(case_id,native_id);
    CREATE INDEX route_record ON case_native(record);
    CREATE VIEW case_field AS
        SELECT DISTINCT a.case_id,f.id,f.structure,f.owner,f.offset,f.name,f.grade,f.path
        FROM case_record a JOIN field_card f ON f.record=a.record;
    CREATE INDEX field_record ON field_card(record);
    CREATE VIEW case_startup AS
        SELECT a.case_id,a.owner,a.slot,a.pc,t.*,e.successful,e.refused,e.blocked,e.choice
        FROM case_hook a JOIN startup_test t USING(region,hook) JOIN startup_effect e USING(effect);
    """)


def verify(db):
    def count(source):
        return db.execute("SELECT count(*) FROM "+source).fetchone()[0]
    for problem in (
        "case_tag t LEFT JOIN component c ON t.value=c.id WHERE t.axis='component' AND c.id IS NULL",
        "case_tag t LEFT JOIN topic c ON t.value=c.id WHERE t.axis='system' AND c.id IS NULL",
        "case_record a LEFT JOIN record r ON r.id=a.record WHERE r.id IS NULL",
        "case_link a LEFT JOIN release_hook r ON r.owner=a.target WHERE a.relation='hook' AND r.id IS NULL",
        "release_hook r LEFT JOIN case_link a ON r.owner=a.target AND a.relation='hook' WHERE a.target IS NULL",
        "case_link a WHERE a.relation='extension' AND a.target NOT IN (SELECT layout FROM extension_field)",
        "case_link a WHERE a.relation='format' AND a.target NOT IN (SELECT target FROM case_resource)",
        "case_native a LEFT JOIN native n ON a.native_id=n.id WHERE n.id IS NULL",
        "development_case a LEFT JOIN case_native n ON n.case_id=a.id WHERE n.case_id IS NULL",
    ):
        require(db.execute("SELECT 1 FROM "+problem+" LIMIT 1").fetchone() is None,"Broken link in "+problem)
    require(count("issue_revision")==count("record WHERE kind='former'"),"Lost a former claim")
    return {name:count(name) for name in ("development_case","case_link","case_native","case_record",
                                           "case_hook","case_field","issue_revision")}
