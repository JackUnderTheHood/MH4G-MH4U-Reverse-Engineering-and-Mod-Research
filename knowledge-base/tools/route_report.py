"""Offline development routes. Every group has a stable order, count and independent source."""

from __future__ import annotations

import json
import re

import database
from native_index import address, require
from route_select import LOOKUP, choose, column, ids, native_key, supported

HEX = set(("pc address start end jpn usa eur site first_link first_slot low high target caller_site "
           "called_address table_jpn table_usa table_eur constructor_jpn constructor_usa constructor_eur "
           "mask active available enabled blocked refused first deletion initializer call registrar descriptor "
           "parent_descriptor type_table return_table factory heap_selector request first_pc slot_reader reader "
           "branch constructor getter cell cell1 cell2 writer1 writer2 vtable peer").split())


def present(row):
    item = dict(row)
    for k,v in item.items():
        if (k in HEX or (k=="slot" and "slot_index" in item) or
                (k=="last" and "factory" in item)) and type(v) is int:
            item[k] = address(v)
        elif (k in ("offset","through") or (k=="begin" and "phase" in item)) and type(v) is int:
            item[k] = ("+" if v>=0 else "-")+hex(abs(v))
        elif k=="details" and v:
            item[k] = json.loads(v)
    return item


class Groups:
    def __init__(self,c,a):
        self.c = c
        self.a = a
        self.data = {}

    def add(self,name,sql,order,*args):
        require(name not in self.data,"Duplicate group "+name)
        total = self.c.execute("SELECT count(*) FROM ("+sql+")",args).fetchone()[0]
        rows = []
        if total>self.a.skip:
            rows = [present(r) for r in self.c.execute(sql+" ORDER BY "+order+" LIMIT ? OFFSET ?",
                                                       (*args,self.a.limit,self.a.skip))]
        self.data[name] = {"total":total,"items":rows}

    def take(self,name,sql,order,values,*,region=None):
        extra = " AND region=?" if region else ""
        self.add(name,sql+LOOKUP+extra,order,ids(values),*([region] if region else []))

    def result(self,selection,**anchor):
        return {"route":selection,"anchor":anchor,"limit":self.a.limit,"skip":self.a.skip,"groups":self.data}


def starts(c,a):
    from browse import parse_hex
    supported(a,{"regional_starts","address","stable_id","family","mode","unpaired","grade","search"})
    require(a.regional_starts,"Use --mode, --family or --unpaired with --regional-starts")
    conditions,params = [],[]
    if a.region or a.address is not None:
        conditions.append("region=?")
        params.append(a.region or "jpn")
    if a.address is not None:
        conditions.append("start=?")
        params.append(parse_hex(a.address))
    if a.stable_id is not None:
        owners = native_key(c,a.stable_id)
        require(owners,"Expected a J12 ID or FUN_ alias")
        conditions.append("native_id=?")
        params.append(owners.pop())
    if a.mode:
        conditions.append("mode=?")
        params.append(a.mode)
    if a.family is not None:
        require(re.fullmatch("G[0-9]{5}",a.family,re.I),"Expected a shape group such as G00003")
        conditions.append("family=?")
        params.append(a.family.upper())
    if a.unpaired:
        require(a.grade is None and not a.stable_id,"Unpaired starts have no J12 mapping row or grade")
        conditions.append("native_id IS NULL")
    if a.grade:
        require(a.grade in ("A","B","C","U"),"Use a regional grade")
        conditions.append("grade=?")
        params.append(a.grade)
    if a.search is not None:
        from route_select import contains
        exp = "family||' '||evidence||' '||ifnull(role,'')||' '||ifnull(native_id,'')"
        test,terms = contains(exp,a.search)
        conditions.append(test)
        params += terms
    groups = Groups(c,a)
    sql = "SELECT * FROM regional_structure_enriched"
    if conditions:
        sql += " WHERE "+" AND ".join(conditions)
    groups.add("starts",sql,"region,start,mode",*params)
    return groups.result("regional-starts",region=a.region or ("jpn" if a.address else "all"),
                         scope="Exact traversal seed. Shape and reach bounds are not function identity or ownership.")


def links(g,s):
    c,a = g.c,g.a
    g.take("cases","SELECT * FROM development_case WHERE id IN ","id",s.cases)
    if s.mode=="list":
        return
    if s.cases:
        g.take("implementation","SELECT * FROM case_link WHERE relation IN ('implementation','verification','guide') "
               "AND case_id IN ","relation,target,case_id",s.cases)
        g.take("dependencies","SELECT * FROM case_link WHERE relation IN ('asset','input','extension','format') "
               "AND case_id IN ","relation,target,case_id",s.cases)
        g.take("stages","SELECT l.case_id,l.target,r.title FROM case_link l JOIN record r ON r.id=l.target "
               "WHERE l.relation='stage' AND l.case_id IN ","length(l.target),l.target,l.case_id",s.cases)
    if s.cases and s.functions:
        g.add("function_context","SELECT * FROM case_native WHERE case_id IN "+LOOKUP+" AND native_id IN "+LOOKUP,
              "native_id,address,record,case_id,basis,via,role,position",ids(s.cases),ids(s.functions))
    if s.pc is not None:
        g.add("exact_sites","SELECT p.*,r.kind,r.grade,r.title,r.path FROM placement p JOIN record r USING(id) "
              "WHERE p.region=? AND p.address=?","p.id,p.role",s.region,s.pc)
        g.add("exact_hooks","SELECT * FROM release_location WHERE region=? AND pc=?","hook",s.region,s.pc)
        g.add("exact_starts","SELECT * FROM regional_structure_enriched WHERE region=? AND start=?",
              "mode",s.region,s.pc)
    if s.hooks:
        g.take("hooks","SELECT * FROM release_location WHERE hook IN ","owner,region",s.hooks,region=s.region)
        g.take("paths","SELECT * FROM release_path WHERE hook IN ","hook,region,start",s.hooks,region=s.region)
        g.take("startup","SELECT t.*,e.cold,e.successful,e.refused,e.blocked,e.choice,e.absent,e.removed "
               "FROM startup_test t JOIN startup_effect e USING(region,effect) WHERE t.hook IN ",
               "t.region,t.address,t.test",s.hooks,region=s.region)
        g.take("lost_callbacks","SELECT t.hook,t.test,t.region,t.effect,l.hook AS absent,h.owner,l.removed_at "
               "FROM startup_test t JOIN startup_loss l USING(effect) JOIN release_hook h ON h.id=l.hook WHERE "
               "t.hook IN ","t.region,t.hook,t.test,l.hook",s.hooks,region=s.region)
    if s.functions:
        g.take("same_function_hooks","SELECT * FROM release_location WHERE jpn_owner IN ",
               "jpn_owner,region,pc",s.functions,region=s.region)
    if s.formats:
        g.take("resource_methods","SELECT * FROM resource_reader WHERE class_name IN ",
               "CASE method WHEN 'read' THEN 0 WHEN 'delete' THEN 1 ELSE 2 END,class_name,region,method",
               s.formats,region=s.region)
    if s.layouts:
        g.take("extension_fields","SELECT * FROM extension_field WHERE layout IN ","layout,offset",s.layouts)
    if s.issues:
        g.take("history","SELECT * FROM issue_revision WHERE earlier IN ","earlier,revision",s.issues)
    if s.records:
        detail = ",details" if a.details else ""
        g.take("evidence","SELECT id,kind,grade,title,path"+detail+" FROM record WHERE id IN ",
               "CASE kind WHEN 'former' THEN 3 WHEN 'source' THEN 2 WHEN 'study' THEN 1 ELSE 0 END,id",s.records)
        g.add("related","SELECT * FROM relation WHERE src IN "+LOOKUP+" OR dst IN "+LOOKUP,
              "src,dst,kind",ids(s.records),ids(s.records))
        g.take("references","SELECT DISTINCT r.id,r.title,r.kind,r.grade,r.path FROM relation e "
               "JOIN record r ON r.id=e.dst WHERE e.kind IN ('study','source','evidence','cites') AND e.src IN ",
               "r.kind,r.id",s.records)

def fields(g,s):
    a = g.a
    if s.fields or s.mode=="structure":
        detail = "*" if a.details else ("id,record,structure,category,owner,name,grade,place,expression,offset,bytes,"
                                        "storage,mask,known_values,jpn,usa,eur,scope,limits,path")
        g.take("structures","SELECT * FROM structure_card WHERE structure IN ","structure",s.objects)
        g.take("fields","SELECT "+detail+" FROM field_card WHERE id IN ",
               "CASE category WHEN 'claim' THEN 0 ELSE 1 END,structure,offset,id",s.fields)
        g.take("positions","SELECT * FROM field_region WHERE id IN ","id,region",s.fields)
        for group,relation in (("accesses","IN ('read','write','access')"),
                               ("context","NOT IN ('read','write','access')")):
            g.take(group,"SELECT * FROM field_use WHERE relation "+relation+" AND id IN ",
                   "id,region,site,relation,record,role,position",s.fields,region=s.region)
        g.add("views","SELECT * FROM field_comparison WHERE src IN "+LOOKUP+" OR dst IN "+LOOKUP,
              "src,dst",ids(s.fields),ids(s.fields))
        if a.offset and not a.owner and not s.query and s.region in (None,"jpn"):
            from browse import parse_hex
            g.add("untyped_displacements","SELECT * FROM argument_access WHERE offset=?","site",parse_hex(a.offset))


def native(g,s,w):
    a,c = g.a,g.c
    if s.types or s.mode=="native_type":
        g.take("types","SELECT * FROM type_binding WHERE class_name IN ","class_name,region",s.types,region=s.region)
        g.take("accessors","SELECT * FROM type_accessor WHERE class_name IN ",
               "class_name,region,getter,cell",s.types,region=s.region)
        g.take("systems","SELECT * FROM system_creation WHERE class_name IN ",
               "class_name,region",s.types,region=s.region)
        g.take("initial_writes","SELECT * FROM system_write WHERE class_name IN ",
               "class_name,region,phase,offset",s.types,region=s.region)
        g.take("extra_entries","SELECT * FROM extra_type WHERE class_name IN ",
               "class_name,region,role,pc",s.types,region=s.region)
        if s.mode=="native_type":
            g.take("subtypes","SELECT region,parent,class_name,type_id,size FROM registered_type WHERE parent IN ",
                   "parent,class_name,region",s.types,region=s.region)
    if s.pc is not None:
        g.add("observed_starts","SELECT region,pc,method,group_size,first_member,peer FROM additional_start "
              "WHERE region=? AND pc=?","method",s.region,s.pc)
        g.add("type_sites","SELECT * FROM type_location WHERE region=? AND pc=?","class_name,role",s.region,s.pc)
        g.add("startup_slots","SELECT region,slot_index,slot,reader,target,mode,registrations FROM class_slot "
              "WHERE region=? AND ? IN (reader,target,slot)","slot_index",s.region,s.pc)
    if s.families:
        g.take("enemy_families","SELECT * FROM enemy_family WHERE family IN ","family",s.families)
        g.take("enemy_methods","SELECT a.family,b.* FROM enemy_method_family a JOIN enemy_method b USING(jpn) "
               "WHERE a.family IN ","a.family,b.jpn",s.families)
    if not s.functions:
        return
    keys = s.functions
    g.take("functions","SELECT n.id,n.alias,n.name,n.status,n.start,n.end,r.jpn,r.usa,r.eur,r.grade,r.basis,"
           "r.authority,r.dc_mode FROM native n JOIN function_cross_reference r USING(id) WHERE n.id IN ",
           "n.id",keys)
    g.take("regional_starts","SELECT * FROM regional_structure_enriched WHERE native_id IN ",
           "native_id,region,start,mode",keys,region=s.region)
    g.take("contracts","SELECT * FROM native_contract WHERE native_id IN ","native_id,finding",keys)
    g.take("roles","SELECT b.native_id,b.site,b.role,b.identity_grade,b.limits,r.* FROM role_binding b "
           "JOIN role_contract r USING(id) WHERE b.native_id IN ","b.native_id,b.site,r.id",keys)
    g.take("function_records","SELECT * FROM native_research WHERE region='jpn' AND native_id IN ",
           "native_id,address,id,role",keys)
    g.take("mentions","SELECT * FROM symbol_mention WHERE native_id IN ","native_id,prefix,report",keys)
    g.take("resource_context","SELECT * FROM resource_reader WHERE native_id IN ",
           "native_id,class_name,region,method",keys,region=s.region)
    g.take("enemy_slots","SELECT a.family,b.* FROM enemy_method_family a JOIN enemy_method b USING(jpn) "
           "WHERE b.indexed_start IN ","b.indexed_start,a.family,b.jpn",keys)
    if a.links=="none":
        return
    if w is not None:
        c.executemany("INSERT OR IGNORE INTO xref VALUES (?,?,?,?,?,?,?,?,?)",database.graph_subset(w,keys))
    if a.direction!="out":
        g.take("callers","SELECT * FROM path_call WHERE dst IN ","dst,site",keys)
    if a.direction!="in":
        g.take("callees","SELECT * FROM path_call WHERE src IN ","src,site",keys)
        g.take("register_calls","SELECT * FROM register_call WHERE src IN ","src,site",keys)
        g.take("jumps","SELECT * FROM inter_range_jump WHERE src IN ","src,site",keys)
        g.take("switches","SELECT * FROM dispatch WHERE src IN ","src,site",keys)


def run(c,a,w=None):
    if a.regional_starts or a.mode or a.family or a.unpaired:
        return starts(c,a)
    s = choose(c,a)
    g = Groups(c,a)
    links(g,s)
    fields(g,s)
    native(g,s,w)
    return g.result(s.mode,query=s.query,region=s.region,object=a.owner,offset=a.offset,match=s.matched_by,
                    scope="Case links are reading routes. Calls and listed owners use JPN. Other regions need their own evidence.")


def display(result):
    print(result["route"]," ".join(str(v) for v in result["anchor"].values() if v))
    for key,group in result["groups"].items():
        if not group["total"] and key not in ("exact_hooks","exact_sites","cases","starts","fields"):
            continue
        print(f'{key}  {group["total"]}  (skip {result["skip"]})')
        for row in group["items"]:
            print("  "+"  ".join(f"{k}={v}" for k,v in row.items() if v is not None))
