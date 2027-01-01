"""Package public tables as inert local data for the standalone HTML explorer."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

from native_index import ROOT, require

# Avoid Python object keys on every row. The reader inflates requested rows on demand.
QUERIES = {
    "cases":"SELECT * FROM development_case ORDER BY id",
    "links":"SELECT * FROM case_link ORDER BY case_id,relation,target",
    "tags":"SELECT * FROM case_tag ORDER BY case_id,axis,value",
    "systems":"SELECT * FROM topic ORDER BY id",
    "components":"SELECT * FROM component ORDER BY id",
    "references":"SELECT * FROM case_record ORDER BY case_id,record,basis,via",
    "natives":"SELECT * FROM case_native ORDER BY case_id,native_id,address,record,basis,via",
    "structure":"SELECT * FROM structure_card ORDER BY structure",
    "fields":"SELECT * FROM field_card ORDER BY id",
    "access":"SELECT * FROM field_use ORDER BY id,relation,region,site,record,position,role",
    "views":"SELECT * FROM field_comparison ORDER BY src,dst",
    "locations":"SELECT * FROM release_location ORDER BY owner,region",
    "paths":"SELECT * FROM release_path ORDER BY hook,region,start",
    "refusals":"SELECT t.region,t.hook,t.test,t.effect,e.successful,e.refused,e.blocked,e.choice,e.absent,e.removed "
               "FROM startup_test t JOIN startup_effect e USING(effect) WHERE t.hook IS NOT NULL ORDER BY 1,2,3",
    "types":"SELECT * FROM type_binding ORDER BY class_name,region",
    "typeSites":"SELECT * FROM type_location ORDER BY class_name,region,role,pc",
    "creation":"SELECT * FROM system_creation ORDER BY class_name,region",
    "systemWrites":"SELECT * FROM system_write ORDER BY class_name,region,phase,offset",
    "accessors":"SELECT * FROM type_accessor ORDER BY class_name,region,getter,cell",
    "extraTypes":"SELECT * FROM extra_type ORDER BY class_name,region,role,pc",
    "slots":"SELECT * FROM class_slot ORDER BY region,slot_index",
    "resources":"SELECT * FROM resource_dispatch ORDER BY class_name,region",
    "methods":"SELECT region,class_name,method,address,record,native_id,mapping_grade FROM resource_reader "
              "ORDER BY class_name,region,method",
    "extensions":"SELECT * FROM extension_field ORDER BY layout,offset",
    "issues":"SELECT earlier,assumption,decision,revision,title,grade,path FROM issue_revision ORDER BY earlier",
    "entries":"SELECT id,start,end,status FROM native ORDER BY id",
    "operations":"SELECT * FROM native_contract ORDER BY native_id,finding",
    "roles":"SELECT b.native_id,b.site,b.role,b.identity_grade,b.limits,r.* FROM role_binding b "
            "JOIN role_contract r USING(id) ORDER BY b.native_id,b.site,r.id",
    "placements":"SELECT id,region,address,role,native_id,position FROM placement ORDER BY region,address,id,role",
    "records":"SELECT id,kind,title,grade,path,json_extract(details,'$.claim') AS claim,"
              "json_extract(details,'$.limits') AS limits,json_extract(details,'$.method') AS method,"
              "json_extract(details,'$.sources') AS sources,json_extract(details,'$.scope') AS scope "
              "FROM record WHERE kind NOT IN ('report','queue','dataset') ORDER BY id",
    "starts":"SELECT region,start,mode,evidence,linked_sites,first_link,table_slots,first_slot,family,instructions,"
             "blocks,low,high,issues,jpn_count,usa_count,eur_count,native_id,grade FROM regional_structure_enriched "
             "ORDER BY region,start,mode",
    "calls":"SELECT CAST(substr(src,5) AS INTEGER) AS caller,site,target,CAST(substr(dst,5) AS INTEGER) AS callee "
            "FROM path_call ORDER BY site,target",
}


def package(db):
    tables = {}
    for key,sql in QUERIES.items():
        cursor = db.execute(sql)
        keys = [col[0] for col in cursor.description]
        require(len(set(keys))==len(keys),"Repeated column in "+key)
        rows = list(map(tuple,cursor))
        tables[key] = {"keys":keys,"rows":rows}
    for key,total in (("entries",26246),("locations",822),("refusals",1644),("starts",105453),("calls",199151),
                      ("types",2937),("typeSites",26775),("creation",189),("systemWrites",48),
                      ("accessors",3241),("extraTypes",4043),("slots",2848)):
        require(len(tables[key]["rows"])==total,"Unexpected count in "+key)
    return json.dumps(tables,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c")


def render(cache=None):
    before = sys.path[:]
    try:
        sys.path[:0] = [str(ROOT/"tools"),str(ROOT)]
        import database
        if cache:
            with closing(database.open_cache(cache)) as db:
                data = package(db)
        else:
            import query
            import sheets
            with closing(sqlite3.connect(":memory:")) as db:
                database.fill(db,sheets.load(query.load_catalog()),full=True)
                database.verify(db)
                data = package(db)
        root = Path(__file__).parent
        css = (root/"explorer.css").read_text(encoding="utf8")
        panel = (root/"explorer.html.in").read_text(encoding="utf8")
        code = (root/"explorer.js").read_text(encoding="utf8")
        require("</script" not in code.lower() and "</style" not in css.lower(),"Unexpected element in viewer files")
        return css,panel,'<script type="application/json" id="explorer-data">'+data+'</script>\n<script>\n'+code+'</script>'
    finally:
        sys.path[:] = before
