"""Resolve one development question to typed anchors. Never borrow an address across regions."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from pathlib import PurePosixPath

from native_index import function_key, require

LOOKUP = "(SELECT value FROM json_each(?))"
MEMBERS = ("id","record","structure","owner","name","expression")
INPUTS = ("trace","feature","history","hook","resource","structure","enemy_family","native_type")
BASE = {"db","limit","skip","details","region","json"}
CHOOSE = {"stable_id","address","stage","component","system","owner","offset","mechanic","search"}


def arguments(p):
    add = p.add_argument_group("development routes and regional starts").add_argument
    add("--trace",nargs="?",const="",metavar="WORDS",help="follow cases, identifiers, evidence and reached calls")
    add("--feature",help="case ID, name or words from an alias")
    add("--history",help="earlier assumption, correction, failure or response")
    add("--hook",help="v1.2.8 callback name, release ID or earlier key")
    add("--resource",help="suffix, signature, class, type ID, named asset or extension layout")
    add("--structure",nargs="?",const="",metavar="WORDS",help="search structured fields, uses and alternatives")
    add("--native-type",help="registered class name or ID, parent, or classification such as different sizes")
    add("--enemy-family",help="enemy family number, e.g. 001, or full family ID")
    add("--regional-starts",action="store_true",help="independent traversal seeds and graph shapes")
    add("--mode",choices=("A32","Thumb"),help="instruction mode in --regional-starts")
    add("--family",help="shape group in --regional-starts, e.g. G00003")
    add("--unpaired",action="store_true",help="starts without an exact row in the JPN-based cross-reference")


def enabled(a):
    return any(getattr(a,k,None) is not None for k in INPUTS) or any(
        getattr(a,k,None) for k in ("regional_starts","mode","family","unpaired"))


def supported(a,options):
    other = [k for k,v in vars(a).items() if k not in BASE|set(options)
             and v is not None and v is not False and not (k=="related_skip" and not v)]
    require(not other,"Unsupported combination with this search: "+", ".join(other))


def ids(values):
    return json.dumps(sorted(values),separators=(",",":"))


def column(c,statement,*parameters):
    return {r[0] for r in c.execute(statement,parameters) if r[0] is not None}


def words(search):
    parts = search.strip().casefold().split()
    require(0<len(parts)<=24,"Use between 1 and 24 words")
    return parts


def contains(expression,text):
    terms = words(text)
    return " AND ".join(["instr(lower("+expression+"),?)>0"]*len(terms)),terms


def by_text(c,sql,expression,text):
    test,args = contains(expression,text)
    return column(c,sql+" WHERE "+test,*args)


def native_key(c,key):
    if re.fullmatch(r"J12-\d{1,5}",key,re.I):
        key = function_key(int(key[4:]))
    return column(c,"SELECT id FROM native WHERE id=? COLLATE NOCASE OR alias=? COLLATE NOCASE",key,key)


def value(c,key,table,label):
    return column(c,f"SELECT {label} FROM {table} WHERE {label}=? COLLATE NOCASE",key)


@dataclass
class Anchors:
    mode: str
    query: str
    region: str | None = None
    pc: int | None = None
    cases: set = field(default_factory=set)
    sites: set = field(default_factory=set)
    records: set = field(default_factory=set)
    fields: set = field(default_factory=set)
    objects: set = field(default_factory=set)
    functions: set = field(default_factory=set)
    hooks: set = field(default_factory=set)
    formats: set = field(default_factory=set)
    layouts: set = field(default_factory=set)
    issues: set = field(default_factory=set)
    families: set = field(default_factory=set)
    assets: set = field(default_factory=set)
    types: set = field(default_factory=set)
    matched_by: str = ""

    def site(self,c):
        # A JPN listing ends at its inclusive last *listed address*. Do not extend to the next entry.
        self.region = self.region or "jpn"
        args = (self.region,self.pc)
        self.sites = column(c,"SELECT id FROM placement WHERE region=? AND address=?",*args)
        self.records.update(self.sites)
        self.hooks = column(c,"SELECT hook FROM released_site WHERE region=? AND pc=?",*args)
        self.functions = column(c,"SELECT native_id FROM mapped_start WHERE region=? AND start=?",*args)
        extra = c.execute("SELECT 1 FROM additional_start WHERE region=? AND pc=?",args).fetchone()
        if self.region=="jpn" and not self.functions and not extra:
            self.functions = column(c,"SELECT id FROM native WHERE ? BETWEEN start AND end",self.pc)
        self.formats = column(c,"SELECT class_name FROM resource_method WHERE region=? AND address=?",*args)
        self.matched_by = ("Additional start outside the original index. A containing span does not own this entry."
                           if extra else "Exact position. A JPN owner or exact regional mapping is separate context.")

    def callback(self,c,term):
        test,terms = contains("owner",term)
        expr = "id=? COLLATE NOCASE OR owner=? COLLATE NOCASE OR history=? COLLATE NOCASE"
        q = "SELECT id FROM release_hook WHERE "
        hooks = column(c,q+expr,term,term,term) or column(c,q+test,*terms)
        if self.region:
            hooks &= column(c,"SELECT hook FROM released_site WHERE region=?",self.region)
        self.hooks = hooks

    def class_name(self,c,term):
        part = " AND region=?" if self.region else ""
        region = [self.region] if self.region else []
        sql = "SELECT class_name FROM type_binding WHERE "
        self.types = column(c,sql+"(class_name=? COLLATE NOCASE OR type_id=? COLLATE NOCASE)"+part,term,term,*region)
        if not self.types:
            test,values = contains("class_name||' '||ifnull(parent,'')||' '||type_id||' '||comparison", term)
            self.types = column(c,sql+test+part,*values,*region)
        self.functions.update(column(c,"SELECT native_id FROM type_location WHERE class_name IN "+LOOKUP+part,
                                     ids(self.types),*region))
        self.formats.update(column(c,"SELECT class_name FROM resource_dispatch WHERE class_name IN "+LOOKUP+part,
                                   ids(self.types),*region))

    def structured(self,c,a):
        clauses,args = [],[]
        if self.query:
            test,vals = contains(" || ' ' || ".join("ifnull(f."+col+",'')" for col in MEMBERS),self.query)
            clauses.append(test)
            args += vals
        if a.owner:
            test,vals = contains("f.owner||' '||f.structure",a.owner)
            clauses.append(test)
            args += vals
        if a.grade:
            clauses.append("f.grade=?")
            args.append(a.grade)
        if self.region:
            clauses.append("x.region=?")
            args.append(self.region)
        if a.offset:
            from browse import parse_hex
            clauses.append(("x" if self.region else "f")+".offset=?")
            args.append(parse_hex(a.offset))
        table = "field_card f"+(" JOIN field_region x ON f.id=x.id" if self.region else "")
        self.fields = column(c,"SELECT f.id FROM "+table+(" WHERE "+" AND ".join(clauses) if clauses else ""),*args)
        self.matched_by = "Only explicit regional field offsets" if self.region else "Recorded coordinates by base"

    def cases_for(self,c,term,history=False):
        expr = "id||' '||title||' '||aliases||' '||mechanic"
        if history:
            expr += "||' '||problem||' '||cause||' '||change||' '||verification||' '||limits"
        # Resolve an explicit case name before searching for words inside longer terms.
        slug = "-".join(term.strip().split())
        self.cases = value(c,term,"development_case","id") or value(c,"case."+slug,"development_case","id")
        if not self.cases:
            self.cases = by_text(c,"SELECT id FROM development_case",expr,term)
        if history:
            # Include the prior wording and the current claim. Their grades and direction stay visible.
            expr = "earlier||' '||assumption||' '||revision||' '||title||' '||details"
            self.issues = by_text(c,"SELECT earlier FROM issue_revision",expr,term)
            self.records.update(self.issues)
            self.records.update(column(c,"SELECT revision FROM issue_revision WHERE earlier IN "+LOOKUP,ids(self.issues)))

    def resource(self,c,term):
        literal = PurePosixPath(term.replace("\\","/")).name
        require(literal and literal!=".","Expected a name, suffix or layout")
        term = literal.removeprefix(".")
        expr = "coalesce(nullif(signature,'unclassified'),'')||' '||ifnull(suffix,'')||' '||class_name||' '||type_id"
        sql = "SELECT class_name FROM resource_dispatch WHERE "
        where = "(suffix=? COLLATE NOCASE OR signature=? COLLATE NOCASE OR class_name=? COLLATE NOCASE OR type_id=? COLLATE NOCASE)"
        self.formats = column(c,sql+where,*([term]*4))
        self.layouts = value(c,term,"extension_field","layout")
        candidates = column(c,"SELECT target FROM case_link WHERE relation IN ('input','asset')")
        self.assets = {s for s in candidates if s.casefold()==term.casefold()}
        if not self.formats and "." in term:
            suffix = term.rsplit(".",1)[1]
            self.formats = column(c,sql+"suffix=? COLLATE NOCASE",suffix)
            self.matched_by = "Suffix only for dispatch. File names require their own explicit links."
        elif not (self.formats or self.layouts or self.assets):
            self.formats = by_text(c,"SELECT class_name FROM resource_dispatch",expr,term)
            self.layouts = by_text(c,"SELECT layout FROM extension_field","layout",term)
            self.assets = {s for s in candidates if all(w in s.casefold() for w in words(term))}
        if self.region:
            self.formats &= column(c,sql+"region=?",self.region)
        if "." not in term or not self.matched_by:
            self.cases.update(column(c,"SELECT case_id FROM case_resource WHERE class_name IN "+LOOKUP,ids(self.formats)))
        self.cases.update(column(c,"SELECT case_id FROM case_link WHERE relation IN ('input','asset','extension') "
                                 "AND target IN "+LOOKUP,ids(self.assets|self.layouts)))

    def key(self,c,term):
        self.functions = native_key(c,term)
        self.records = value(c,term,"record","id")
        self.fields = value(c,term,"field_card","id")
        self.cases = value(c,term,"development_case","id")
        self.hooks = value(c,term,"release_hook","id")
        self.objects = value(c,term,"structure_card","structure")
        if re.fullmatch(r"Q(?:[1-9]|1[0-9]|2[0-5])",term,re.I):
            self.cases.update(column(c,"SELECT case_id FROM case_link WHERE relation='stage' AND target=?",term.upper()))
        if self.objects:
            self.fields.update(column(c,"SELECT id FROM field_card WHERE structure IN "+LOOKUP,ids(self.objects)))
        if not self.functions and re.fullmatch(r"J12-\d+|FUN_[a-f0-9]{8}",term,re.I):
            raise ValueError("Unknown Japanese listing identity")

    def phrase(self,c,term):
        self.key(c,term)
        if re.fullmatch(r"0[xX][a-fA-F0-9]{1,8}",term):
            self.mode = "address"
            self.pc = int(term,16)
            self.site(c)
        elif re.fullmatch(r"Q(?:[1-9]|1[0-9]|2[0-5])",term,re.I):
            self.cases.update(column(c,"SELECT case_id FROM case_link WHERE relation='stage' AND target=?",term.upper()))
        elif self.cases or self.functions or self.records or self.fields or self.hooks:
            return
        else:
            self.cases_for(c,term)
            if self.cases:
                return
            self.callback(c,term)
            self.functions.update(by_text(c,"SELECT id FROM native","ifnull(name,'')",term))
            self.functions.update(by_text(c,"SELECT b.native_id FROM role_binding b JOIN role_contract r USING(id)",
                                         "r.id||' '||r.title||' '||r.aliases",term))
            if not (self.hooks or self.functions or self.cases):
                self.cases_for(c,term,True)
                self.records.update(by_text(c,"SELECT id FROM record","title",term))
                self.fields.update(by_text(c,"SELECT id FROM field_card","structure||' '||owner||' '||name",term))
                self.resource(c,term)

    def finish(self,c):
        # Expand outward from the requested level once. Do not treat all members of a case as a match.
        primary = set(self.cases)
        if self.pc is not None:
            self.types.update(column(c,"SELECT class_name FROM type_location WHERE region=? AND pc=?",
                                     self.region,self.pc))
        if self.mode=="enemy_family":
            self.functions.update(column(c,"SELECT native_id FROM enemy_family WHERE family IN "+LOOKUP,ids(self.families)))
        if self.layouts:
            self.records.update(column(c,"SELECT evidence FROM extension_field WHERE layout IN "+LOOKUP,ids(self.layouts)))
        if self.mode=="resource" or self.formats and self.pc is None:
            region = " AND region=?" if self.region else ""
            self.records.update(column(c,"SELECT record FROM resource_method WHERE class_name IN "+LOOKUP+region,
                                       ids(self.formats),*([self.region] if self.region else [])))
        if self.records:
            self.hooks.update(column(c,"SELECT hook FROM released_site WHERE authority IN "+LOOKUP,ids(self.records)))
            self.issues.update(column(c,"SELECT earlier FROM issue_revision WHERE revision IN "+LOOKUP+
                                      " OR earlier IN "+LOOKUP,ids(self.records),ids(self.records)))
            self.records.update(column(c,"SELECT revision FROM issue_revision WHERE earlier IN "+LOOKUP,ids(self.issues)))
            self.records.update(self.issues)
        if self.hooks:
            self.records.update(column(c,"SELECT authority FROM released_site WHERE hook IN "+LOOKUP,ids(self.hooks)))
            self.cases.update(column(c,"SELECT case_id FROM case_hook WHERE hook IN "+LOOKUP,ids(self.hooks)))
        direct_fields = set(self.fields)
        if self.records:
            if not (self.mode=="resource" and self.matched_by):
                self.cases.update(column(c,"SELECT case_id FROM case_record WHERE record IN "+LOOKUP,ids(self.records)))
            self.fields.update(column(c,"SELECT id FROM field_card WHERE record IN "+LOOKUP,ids(self.records)))
            self.fields.update(column(c,"SELECT id FROM field_use WHERE record IN "+LOOKUP,ids(self.records)))
            if self.pc is None:
                self.functions.update(column(c,"SELECT native_id FROM placement WHERE region='jpn' AND id IN "+LOOKUP,
                                             ids(self.records)))
        if direct_fields and self.mode in ("structure","id","trace") and self.pc is None:
            self.cases.update(column(c,"SELECT case_id FROM case_field WHERE id IN "+LOOKUP,ids(self.fields)))
            self.records.update(column(c,"SELECT record FROM field_card WHERE id IN "+LOOKUP,ids(self.fields)))
            self.functions.update(column(c,"SELECT native_id FROM field_use WHERE relation!='format context' AND id IN "+
                                         LOOKUP,ids(direct_fields)))
        if self.functions and not (self.mode=="resource" and self.matched_by):
            self.cases.update(column(c,"SELECT case_id FROM case_native WHERE native_id IN "+LOOKUP,ids(self.functions)))
        if primary and self.mode!="resource":
            self.functions.update(column(c,"SELECT native_id FROM case_native WHERE case_id IN "+LOOKUP,ids(primary)))
            self.fields.update(column(c,"SELECT id FROM case_field WHERE case_id IN "+LOOKUP,ids(primary)))
            self.hooks.update(column(c,"SELECT hook FROM case_hook WHERE case_id IN "+LOOKUP,ids(primary)))
            self.records.update(column(c,"SELECT record FROM case_record WHERE case_id IN "+LOOKUP,ids(primary)))
            self.formats.update(column(c,"SELECT class_name FROM case_resource WHERE case_id IN "+LOOKUP,ids(primary)))
            self.layouts.update(column(c,"SELECT target FROM case_link WHERE relation='extension' AND case_id IN "+
                                       LOOKUP,ids(primary)))
        elif self.functions and not self.records:
            self.records.update(column(c,"SELECT id FROM placement WHERE region='jpn' AND native_id IN "+LOOKUP,
                                       ids(self.functions)))
            self.fields.update(column(c,"SELECT id FROM field_use WHERE native_id IN "+LOOKUP,ids(self.functions)))
        if self.fields:
            self.objects.update(column(c,"SELECT structure FROM field_card WHERE id IN "+LOOKUP,ids(self.fields)))
        if self.records:
            self.issues.update(column(c,"SELECT earlier FROM issue_revision WHERE revision IN "+LOOKUP,ids(self.records)))
        if self.mode!="native_type" and self.pc is None:
            self.types.update(self.formats)
            if self.functions:
                self.types.update(column(c,"SELECT class_name FROM type_location WHERE native_id IN "+LOOKUP,
                                         ids(self.functions)))


def choose(c,a):
    from browse import ALIASES,lookup,parse_hex
    supported(a,set(INPUTS)|CHOOSE|{"links","direction","grade","evidence"})
    options = [(key,getattr(a,key)) for key in ("feature","history","hook","resource","enemy_family","native_type",
               "stage","component","system","stable_id","evidence","address","mechanic","search")
               if getattr(a,key,None) is not None]
    if a.structure is not None or a.owner is not None or a.offset is not None:
        options.append(("structure",a.structure or ""))
        if a.offset is not None:
            parse_hex(a.offset)
        if a.owner is not None:
            words(a.owner)
    if a.trace:
        options.append(("trace",a.trace))
    require(len(options)<=1,"Choose one search. Combine --object, --offset and --structure for a field.")
    require(a.links in (None,"reached","none"),"Use --links reached or none in a development trace")
    mode,term = options[0] if options else ("list","")
    require(mode=="structure" or not a.grade,"Use --grade with --structure or --regional-starts")
    if mode not in ("structure","list"):
        words(term)
    term = term.strip()
    mode = {"stable_id":"id","evidence":"id","mechanic":"feature","search":"trace"}.get(mode,mode)
    result = Anchors(mode,term,a.region)
    if mode=="list":
        result.cases = column(c,"SELECT id FROM development_case")
        return result
    if mode=="structure":
        result.structured(c,a)
    elif mode=="address":
        result.pc = parse_hex(term)
        result.site(c)
    elif mode=="id":
        result.key(c,term)
    elif mode=="trace":
        result.phrase(c,term)
    elif mode=="resource":
        result.resource(c,term)
    elif mode=="hook":
        result.callback(c,term)
    elif mode=="native_type":
        result.class_name(c,term)
    elif mode=="enemy_family":
        if term.isdigit():
            term = f"mh4.ai.family.{int(term):03d}"
        result.families = value(c,term,"enemy_family","family")
    elif mode in ("history","feature"):
        result.cases_for(c,term,mode=="history")
    elif mode in ("system","component"):
        table = "topic" if mode=="system" else "component"
        keys = lookup(term,dict(c.execute("SELECT id,title FROM "+table)),ALIASES if mode=="component" else None)
        result.cases = column(c,"SELECT case_id FROM case_tag WHERE axis=? AND value IN "+LOOKUP,mode,ids(keys))
    elif mode=="stage":
        result.records.add(term)
        result.cases = column(c,"SELECT case_id FROM case_link WHERE relation='stage' AND target=?",term)
    result.finish(c)
    return result
