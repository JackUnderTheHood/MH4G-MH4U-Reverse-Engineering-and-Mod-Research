"""Join independently measured structures, resource readers and release observations in SQLite."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from native_index import ROOT, records, require
import regional_evidence
import startup_tables as launch

REGIONS = ("jpn","usa","eur")
ADDITIONS = ROOT/"regional/release-paths.tsv"


def release_paths(images=None):
    """Reuse the older path rows by exact site. Reproduce all candidates when images are supplied."""
    hooks = list(records(launch.HOOKS))
    ids = {r["history"]:r["id"] for r in hooks if r["history"]}
    rows = [dict(r,hook=ids[r["hook"]]) for r in regional_evidence.load("sites")]
    rows.extend(records(ADDITIONS))
    sites = {(h["id"],g):h[g] for h in hooks for g in REGIONS if h[g]}
    actual = Counter((r["hook"],r["region"]) for r in rows)
    require(len(rows)==1104 and set(sites)==set(actual) and
            len({(r["hook"],r["region"],r["start"]) for r in rows})==len(rows),"Release path coverage")
    for r in rows:
        key = r["hook"],r["region"]
        require(r["pc"]==sites[key] and int(r["paths"])==actual[key] and
                int(r["pc"],16)-int(r["start"],16)==int(r["displacement"]) and
                0<=int(r["ordinal"])<int(r["count"]),"Release path identity")
    if images is not None:
        import regional_blocks
        import stock_flow
        tracers = {}
        for region in REGIONS:
            survey = stock_flow.Walk(region,images[region]).survey()
            for name,data in stock_flow.outputs(survey):
                require((stock_flow.FOLDER/name).read_bytes()==data,"Changed starts "+name)
            _,tracers[region] = regional_evidence.sample_paths(region,regional_blocks.serial(survey),hooks)
            del survey
        found = sorted(tuple(map(str,values)) for values in regional_evidence.site_rows(hooks,tracers))
        require(found==sorted(tuple(r.values()) for r in rows),"New or changed release paths")
    return rows


def insert(db,table,rows,columns,integer="",primary="",rename=None):
    """The callers pass fixed schema names. All data go through bound parameters."""
    cols = columns.split()
    types = set(integer.split())
    rename = rename or {}
    names = [rename.get(k,k) for k in cols]
    fields = ['"'+name+'" '+("INTEGER" if col in types else "TEXT") for col,name in zip(cols,names)]
    if primary:
        fields.append(f"PRIMARY KEY({primary})")
    db.execute(f'CREATE TABLE {table}('+','.join(fields)+')')
    def values():
        for r in rows:
            require(list(r)==cols,"Unexpected columns in "+table)
            yield tuple(None if not r[k] else int(r[k].lstrip("+"),0) if k in types else r[k] for k in cols)
    db.executemany(f'INSERT INTO {table} VALUES ('+','.join("?"*len(cols))+')',values())


def startup(db):
    confirmed = launch.verify()
    hooks = list(records(launch.HOOKS))
    insert(db,"release_hook",hooks," ".join(launch.HOOK),"jpn usa eur jpn_slot usa_slot eur_slot","id")
    db.executescript("""
    CREATE UNIQUE INDEX primary_callback ON release_hook(owner);
    CREATE TABLE released_site(hook TEXT, region TEXT, pc INTEGER, slot INTEGER, authority TEXT,
        PRIMARY KEY(region,pc),UNIQUE(region,slot),UNIQUE(hook,region));
    """)
    db.executemany("INSERT INTO released_site VALUES (?,?,?,?,?)",
                   ((h["id"],g,int(h[g],16),int(h[g+"_slot"]),h["history"] or launch.ADDED[h["owner"]])
                    for g in REGIONS for h in hooks if h[g]))
    insert(db,"release_path",release_paths(),regional_evidence.SCHEMAS["sites"],
           "pc start count ordinal displacement paths","hook,region,start")
    insert(db,"startup_test",records(launch.CASES)," ".join(launch.CASE),"address","region,test,address")
    insert(db,"startup_effect",records(launch.EFFECTS)," ".join(launch.EFFECT),
           "cold tries successful attempts_at_site "+" ".join(launch.FLAGS[:-1]),"effect")
    db.executescript("""
    CREATE INDEX release_by_start ON release_path(region,start);
    CREATE INDEX release_by_pc ON release_path(region,pc);
    CREATE INDEX test_by_hook ON startup_test(hook,region);
    CREATE INDEX test_by_effect ON startup_test(effect);
    CREATE TABLE startup_loss(effect TEXT,hook TEXT,removed_at INTEGER,PRIMARY KEY(effect,hook)) WITHOUT ROWID;
    CREATE INDEX by_absence ON startup_loss(hook,effect);
    """)
    for g,(_,_,effects) in confirmed.items():
        ids = {int(h[g],16):h["id"] for h in hooks if h[g]}
        for key,row in effects.items():
            removed = {p:i for i,p in enumerate(row["disabled"],1)}
            db.executemany("INSERT INTO startup_loss VALUES (?,?,?)",
                           ((key,ids[p],removed.get(p)) for p in row["absent"]))


def technical(db):
    folder = ROOT/"formats"
    insert(db,"resource_dispatch",records(folder/"dispatch.tsv"),
           "region type_id population signature suffix class_name initializer registration descriptor "
           "parent size type_table factory vtable delete type_getter suffix_getter read first_stream slot_3c",
           "initializer registration descriptor parent size type_table factory vtable delete type_getter "
           "suffix_getter read first_stream slot_3c","region,class_name",{"delete":"delete_pc"})
    insert(db,"resource_method",records(folder/"roles.tsv"),"region class_name method address record",
           "address","region,class_name,method")
    insert(db,"extension_field",records(folder/"extensions.tsv"),"layout bytes name offset stride count type rule evidence",
           "bytes offset stride count","layout,offset")
    insert(db,"native_contract",records(ROOT/"research/native/contracts.tsv"),
           "finding native_id mode scope arguments result hook_sites hook_names related",primary="finding")
    insert(db,"role_contract",records(ROOT/"functions/contracts.tsv"),
           "id title aliases former_names summary scope bounds prototype prototype_confidence abi inputs returns "
           "reads writes observed inference candidate retired unknowns hardware card_sha256",primary="id")
    insert(db,"role_binding",records(ROOT/"functions/associations.tsv"),
           "id site role native_id basis identity_grade limits","site")
    folder = ROOT/"regional"
    insert(db,"enemy_family",records(folder/"enemy-families.tsv"),
           "family native_id selectors cases allocation_bytes constructor_jpn constructor_usa constructor_eur "
           "table_jpn table_usa table_eur",
           "cases allocation_bytes constructor_jpn constructor_usa constructor_eur table_jpn table_usa table_eur",
           "family")
    methods = list(records(folder/"enemy-methods.tsv"))
    insert(db,"enemy_method",methods,"jpn usa eur indexed_start references families labeled_slots",
           "jpn usa eur references","jpn",{"references":"uses"})
    db.executescript("""
    CREATE TABLE enemy_method_family(jpn INTEGER,family TEXT,PRIMARY KEY(jpn,family)) WITHOUT ROWID;
    CREATE INDEX family_reverse ON enemy_method_family(family,jpn);
    CREATE UNIQUE INDEX method_us ON enemy_method(usa);
    CREATE UNIQUE INDEX method_eu ON enemy_method(eur);
    CREATE INDEX method_by_pc ON resource_method(region,address);
    CREATE INDEX method_by_record ON resource_method(record);
    CREATE INDEX native_contract_id ON native_contract(native_id);
    CREATE INDEX binding_by_id ON role_binding(native_id);
    CREATE INDEX binding_by_site ON role_binding(site);
    """)
    db.executemany("INSERT INTO enemy_method_family VALUES (?,?)",
                   ((int(r["jpn"],16),"mh4.ai.family."+i) for r in methods for i in r["families"].split(";")))



def classes(db):
    """Register startup positions independently of the JPN-based list of function names."""
    import class_directory as directory

    insert(db,"class_slot",records(directory.STARTS)," ".join(directory.SLOTS),
           "slot_index slot reader target registrations","region,slot_index")
    insert(db,"registered_type",records(directory.CLASSES)," ".join(directory.COLUMNS),
           "slot_index ordinal size flags selector initializer call registrar instructions descriptor "
           "parent_descriptor type_table return_table factory heap_selector request first_pc first_offset first_bytes",
           "region,class_name")
    db.executescript("""
    CREATE UNIQUE INDEX slot_pc ON class_slot(region,target);
    CREATE UNIQUE INDEX class_address ON registered_type(region,descriptor);
    CREATE UNIQUE INDEX class_factory ON registered_type(region,factory);
    CREATE UNIQUE INDEX class_key ON registered_type(region,type_id);
    CREATE UNIQUE INDEX class_sequence ON registered_type(region,slot_index,ordinal);
    CREATE INDEX subtypes ON registered_type(region,parent);
    CREATE VIEW type_binding AS
        SELECT t.*,s.slot,s.reader,s.mode,s.registrations,
               i.native_id AS initializer_id,ir.grade AS initializer_grade,
               f.native_id AS factory_id,fr.grade AS factory_grade,
               j.size AS jpn_size,u.size AS usa_size,e.size AS eur_size,
               CASE WHEN j.class_name IS NULL THEN 'Western only'
                    WHEN u.class_name IS NULL THEN 'JPN only'
                    WHEN j.size!=u.size OR u.size!=e.size THEN 'different sizes'
                    ELSE 'same size' END AS comparison
        FROM registered_type t JOIN class_slot s USING(region,slot_index)
        LEFT JOIN mapped_start i ON i.region=t.region AND i.start=t.initializer
        LEFT JOIN mapped_start f ON f.region=t.region AND f.start=t.factory
        LEFT JOIN function_cross_reference ir ON ir.id=i.native_id
        LEFT JOIN function_cross_reference fr ON fr.id=f.native_id
        LEFT JOIN registered_type j ON j.region='jpn' AND j.class_name=t.class_name
        LEFT JOIN registered_type u ON u.region='usa' AND u.class_name=t.class_name
        LEFT JOIN registered_type e ON e.region='eur' AND e.class_name=t.class_name;
    CREATE TABLE type_location(
        region TEXT,class_name TEXT,role TEXT,pc INTEGER,native_id TEXT,
        PRIMARY KEY(region,class_name,role,pc)) WITHOUT ROWID;
    """)
    for key in ("initializer","factory","call","descriptor","type_table","request","first_pc"):
        start = key if key in ("initializer","factory") else ("initializer" if key=="call" else None)
        link = f"LEFT JOIN mapped_start m ON m.region=t.region AND m.start=t.{start}" if start else ""
        owner = "m.native_id" if start else "NULL"
        db.execute(f"""INSERT INTO type_location
            SELECT t.region,t.class_name,?,t.{key},{owner} FROM registered_type t
            {link} WHERE t.{key} IS NOT NULL""",(key,))
    db.executescript("""
    CREATE INDEX type_pc ON type_location(region,pc);
    CREATE INDEX type_reverse ON type_location(native_id);
    """)
    import type_methods as tm
    insert(db,"system_creation",records(tm.SYSTEMS)," ".join(tm.SYSTEM_KEYS),
           " ".join(k for k in tm.SYSTEM_KEYS if k not in ("region","class_name","status","repeat")),
           "region,class_name")
    insert(db,"system_write",records(tm.SPOTS)," ".join(tm.SPOT_KEYS),
           "offset pc begin width value","region,class_name,phase,offset")
    insert(db,"type_accessor",records(tm.METHODS)," ".join(tm.METHOD_KEYS),
           "descriptor getter cell","region,cell")
    insert(db,"type_peer",records(tm.PEERS)," ".join(tm.PEER_KEYS),
           "group_size jpn usa eur dc_line dc_eur_line","jpn")
    db.executescript("""
    CREATE INDEX type_pointer ON type_accessor(region,getter);
    CREATE INDEX type_identity ON type_accessor(class_name);
    CREATE UNIQUE INDEX other_usa ON type_peer(usa);
    CREATE UNIQUE INDEX other_eur ON type_peer(eur);
    INSERT INTO type_location
        SELECT DISTINCT region,class_name,'getter',getter,NULL FROM type_accessor;
    INSERT INTO type_location
        SELECT region,class_name,'accessor cell',cell,NULL FROM type_accessor;
    INSERT INTO type_location
        SELECT t.region,t.class_name,'constructor',t.constructor,m.native_id
        FROM system_creation t LEFT JOIN mapped_start m ON t.region=m.region AND t.constructor=m.start
        WHERE t.constructor IS NOT NULL;
    """)
    for name in ("vtable","cell1","writer1","cell2","writer2"):
        db.execute(f"""INSERT INTO type_location
            SELECT region,class_name,?,{name},NULL FROM system_creation WHERE {name} IS NOT NULL""",(name,))
    db.executescript("""
    CREATE TABLE additional_start(region TEXT,pc INTEGER,method TEXT,first_member TEXT,
        group_size INTEGER,peer INTEGER,PRIMARY KEY(region,pc)) WITHOUT ROWID;
    """)
    for reg in REGIONS:
        db.execute(f"""INSERT INTO additional_start
            SELECT ?,l.pc,l.role,coalesce(t.class_name,min(CASE WHEN x.ordinal=0 OR l.role!='initializer' THEN l.class_name END)),count(*),t.jpn
            FROM type_location l JOIN registered_type x USING(region,class_name)
            LEFT JOIN type_peer t ON t.{reg}=l.pc AND t.method=l.role
            WHERE l.region=? AND l.role IN ('getter','factory','initializer') AND l.native_id IS NULL
            GROUP BY l.pc,l.role,t.class_name,t.jpn""",(reg,reg))
    db.executescript("""
    CREATE VIEW extra_type AS
        SELECT l.region,l.class_name,l.role,a.pc,a.group_size,a.first_member,
            s.mode AS prior_structure,s.evidence AS prior_evidence,
            p.jpn,p.usa,p.eur,coalesce(p.support,'no unique Japanese peer') AS support,
            p.dc_table,p.dc_line,p.dc_mode,p.dc_eur_line
        FROM additional_start a JOIN type_location l ON a.region=l.region AND a.pc=l.pc AND a.method=l.role
        LEFT JOIN type_peer p ON p.jpn=a.peer
        LEFT JOIN regional_structure s ON s.region=a.region AND s.start=a.pc;
    """)

def install(db):
    startup(db)
    technical(db)
    db.executescript("""
    CREATE TABLE mapped_start(region TEXT,start INTEGER,native_id TEXT,
        PRIMARY KEY(region,start),UNIQUE(native_id,region)) WITHOUT ROWID;
    INSERT INTO mapped_start SELECT 'jpn',jpn,id FROM function_cross_reference;
    INSERT INTO mapped_start SELECT 'usa',usa,id FROM function_cross_reference WHERE usa IS NOT NULL;
    INSERT INTO mapped_start SELECT 'eur',eur,id FROM function_cross_reference WHERE eur IS NOT NULL;
    CREATE TABLE shape_count AS SELECT family,
        sum(region='jpn') AS jpn_count,sum(region='usa') AS usa_count,sum(region='eur') AS eur_count
        FROM regional_family GROUP BY family;
    CREATE UNIQUE INDEX unique_shape ON shape_count(family);
    CREATE VIEW regional_structure_enriched AS
        SELECT s.*,g.family,g.instructions,g.blocks,g.low,g.high,g.issues,
               n.jpn_count,n.usa_count,n.eur_count,m.native_id,x.role,x.grade,x.basis,x.authority,x.dc_mode
        FROM regional_structure s JOIN regional_family g USING(region,start,mode)
        JOIN shape_count n USING(family)
        LEFT JOIN mapped_start m USING(region,start)
        LEFT JOIN function_cross_reference x ON x.id=m.native_id;
    CREATE VIEW release_location AS
        SELECT a.region,a.pc,a.slot,a.hook,b.owner,b.component,b.phase,b.unit,a.authority,
               p.native_id AS jpn_owner,p.position AS jpn_position
        FROM released_site a JOIN release_hook b ON a.hook=b.id
        LEFT JOIN placement p ON p.id=a.authority AND p.region='jpn' AND p.role='hook';
    CREATE VIEW resource_reader AS
        SELECT a.region,a.signature,a.suffix,a.type_id,a.class_name,a.population,b.method,b.address,b.record,
               m.native_id,x.grade AS mapping_grade
        FROM resource_dispatch a JOIN resource_method b USING(region,class_name)
        LEFT JOIN mapped_start m ON m.region=b.region AND m.start=b.address
        LEFT JOIN function_cross_reference x ON x.id=m.native_id;
    """)
    classes(db)


def verify(db):
    totals = {"class_slot":2848,"registered_type":2937,"type_binding":2937,"type_location":26775,
              "type_accessor":3241,"type_peer":1254,"system_creation":189,"system_write":48,"additional_start":3960,
              "regional_structure_enriched":105453,"shape_count":33862,
              "release_hook":281,"released_site":822,"release_location":822,"release_path":1104,
              "startup_test":6189,"startup_effect":1129,"resource_dispatch":275,
              "resource_reader":1736,"extension_field":70,"native_contract":34,"role_contract":159,
              "role_binding":166,"enemy_family":56,"enemy_method":1273,"enemy_method_family":4760}
    for table,size in totals.items():
        require(db.execute("SELECT count(*) FROM "+table).fetchone()[0]==size,"Wrong "+table+" count")
    for condition in (
        "SELECT 1 FROM type_location WHERE role='getter' AND native_id IS NOT NULL",
        "SELECT 1 FROM additional_start a JOIN mapped_start m ON a.region=m.region AND a.pc=m.start",
        "SELECT 1 FROM additional_start a LEFT JOIN type_peer p ON a.peer=p.jpn "
        "WHERE a.region='jpn' AND (a.peer IS NULL OR a.pc!=p.jpn OR a.group_size!=p.group_size)",
        "SELECT 1 FROM system_creation s JOIN registered_type t USING(region,class_name) WHERE t.factory!=s.factory",
        "SELECT 1 FROM system_creation t LEFT JOIN type_accessor m ON t.region=m.region AND t.vtable+20=m.cell "
        "WHERE t.status='returned' AND (t.getter IS NOT m.getter OR t.class_name IS NOT m.class_name)",
        "SELECT 1 FROM system_creation WHERE (status='returned')!=(vtable IS NOT NULL)",
        "SELECT 1 FROM type_binding WHERE initializer!=(SELECT target FROM class_slot s "
        "WHERE s.region=type_binding.region AND s.slot_index=type_binding.slot_index)",
        "SELECT 1 FROM class_slot s WHERE registrations!=(SELECT count(*) FROM registered_type t "
        "WHERE t.region=s.region AND t.slot_index=s.slot_index)",
        "SELECT 1 FROM type_binding WHERE comparison='Western only' AND "
        "(factory_id IS NOT NULL OR initializer_id IS NOT NULL)",
        "SELECT 1 FROM type_binding u JOIN type_binding j USING(class_name) WHERE j.region='jpn' AND "
        "(u.initializer_id IS NOT j.initializer_id OR u.factory_id IS NOT j.factory_id)",
        "SELECT 1 FROM resource_dispatch r LEFT JOIN registered_type t USING(region,class_name) "
        "WHERE t.class_name IS NULL OR t.type_id!=r.type_id OR t.factory!=r.factory",
        "SELECT 1 FROM enemy_method_family a LEFT JOIN enemy_family b USING(family) WHERE b.family IS NULL",
        "SELECT 1 FROM enemy_method a LEFT JOIN native b ON a.indexed_start=b.id "
        "WHERE a.indexed_start IS NOT NULL AND (b.start IS NULL OR b.start!=a.jpn)",
        "SELECT 1 FROM enemy_method m WHERE m.uses!=(SELECT count(*) FROM enemy_method_family a WHERE a.jpn=m.jpn)",
        "SELECT 1 FROM released_site a LEFT JOIN placement p ON a.region=p.region AND a.authority=p.id "
        "AND p.address=a.pc AND p.role='hook' WHERE p.id IS NULL",
        "SELECT 1 FROM release_path p LEFT JOIN regional_structure s ON s.region=p.region AND s.start=p.start "
        "AND s.mode='A32' WHERE s.start IS NULL",
        "SELECT 1 FROM resource_method m LEFT JOIN record r ON m.record=r.id WHERE r.id IS NULL",
        "SELECT 1 FROM extension_field m LEFT JOIN record r ON m.evidence=r.id WHERE r.id IS NULL",
        "SELECT 1 FROM startup_test t LEFT JOIN startup_effect e USING(effect,region) WHERE e.effect IS NULL",
        "SELECT 1 FROM startup_test t LEFT JOIN startup_loss l USING(effect,hook) "
        "WHERE t.hook IS NOT NULL AND l.effect IS NULL",
    ):
        require(db.execute(condition+" LIMIT 1").fetchone() is None,"Invalid join "+condition)
    return totals


if __name__=="__main__":
    import argparse
    p = argparse.ArgumentParser(description="Check release site reachability, optionally against three stock programs")
    p.add_argument("--config",type=Path)
    args = p.parse_args()
    from verify_ports import images
    print(len(release_paths(images(args.config) if args.config else None)),"release paths")
