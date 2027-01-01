// Bind only to the embedded tables. Render all values as text or buttons.
"use strict";
const openNative = (() => {
  const tab = el("modes"), list = el("matches"), card = el("card"), input = el("lookup");
  const domain = el("domain"), facet = el("facet"), back = el("back");
  const store = new Map(), tables = new Map(), stack = [];
  const hex = (n,w=8) => n==null?"—":"0x"+n.toString(16).toUpperCase().padStart(w,"0");
  const offset = n => n==null?"—":(n<0?"-":"+")+hex(Math.abs(n),1);
  const short = id => "J12-"+String(id).padStart(5,"0");
  const upper = s => (s||"").toUpperCase();
  const uniq = values => [...new Set(values.filter(Boolean))];
  const byId = id => entries[Number(id.slice(4))-1];
  const text = (...values) => values.filter(x=>x!=null&&x!=="").join(" · ");
  const spaces = (...values) => values.join(" ").toLowerCase();
  const label = (x,value) => !value||value==="U"?null:x+" "+value;
  let payload, table = "entries", matches = [], activeIndex = 0;
  const sliceSize = 10;
  const settings = {
    graph:["J12 ID, alias, Japanese address or role","The listed end is inclusive. Follow individual call sites in either direction."],
    cases:["Q22, GP ring, target cycle, historical problem…","Each outcome is limited to the problem and checks on its card."],
    fields:["MonsterState +0x3E8, AF018, owner or field…","Choose a build for explicit offsets only. Similar addresses can have different owners."],
    locations:["Callback, address, component, release or historical ID…","Only exact v1.2.8 sites. A Japanese listing owner gives context."],
    resources:["Suffix, class, type ID or method address…","Dispatch identifies a class. Inspect a file independently before editing."],
    types:["sQuest, type ID, J12 ID, parent=MtObject or 0x address…","Select a build and compare sizes, first writes, constructor returns and supplementary entries."],
    slots:["Reader, slot or target address, #index or class name…","A startup slot can register several types. The slot index starts at zero."],
    extensions:["Layout, field or offset, e.g. VGQ1…","Project and storage layouts. Check the containing format before writing."],
    starts:["Exact address, J12 ID, graph family or role…","Independent seeds. A missing J12 row does not establish regional exclusivity."],
    issues:["Earlier wording, correction, decision, AF097…","Earlier statements are for comparison. Read the current record."],
    records:["ID, study, source, method, address or claim…","Use the CLI for the full report inventory and source relationships."]
  };
  function source(name) {
    if (!payload) payload=JSON.parse(el("explorer-data").textContent);
    return payload[name];
  }
  function rows(name) {
    if (!store.has(name)) {
      const {keys,rows}=source(name);
      store.set(name,rows.map(values=>{
        const r={};
        for (let i=0;i<keys.length;i++) r[keys[i]]=values[i];
        return r;
      }));
    }
    return store.get(name);
  }
  function index(name,key="id") {
    const k=name+"."+key;
    if (!tables.has(k)) {
      const group=new Map();
      for (const r of rows(name)) {
        if (!group.has(r[key])) group.set(r[key],[]);
        group.get(r[key]).push(r);
      }
      tables.set(k,group);
    }
    return tables.get(k);
  }
  const group = (name,value,key) => index(name,key).get(value)||[];
  const first = (name,value,key) => group(name,value,key)[0];
  const record = k => first("records",k);
  const caseLinks = (id,type) => group("links",id,"case_id").filter(r=>r.relation===type).map(r=>r.target);
  const caseIds = (name,key,value) => uniq(group(name,value,key).map(r=>r.case_id));
  const sites = id => group("placements",id);
  const linked = key => group("access",key);
  function button(title,click,cls="link") {
    const b=node("button",title,cls);
    b.onclick=click;
    return b;
  }
  function open(target,key,title=key,region="") {
    return button(title,()=>go(target,key,region));
  }
  function native(id,title=id) {
    return id?open("graph",id,title):node("span","Unassigned");
  }
  function evidence(k) {
    return record(k)?open("records",k):node("span",k);
  }
  function header(code,title,summary) {
    card.append(node("p",code,"kicker"),node("h2",title));
    if (summary) card.append(node("p",summary,"lede"));
  }
  function note(content,boundary=false) {
    if (content) card.append(node("p",content,boundary?"boundary":"note"));
  }
  function sub(title,message) {
    if (message) card.append(node("h3",title),node("p",message));
  }
  function chips(title,items) {
    if (!items.length) return;
    const box=node("div",null,"tokens");
    for (const item of items) box.append(typeof item==="string"?node("span",item):item);
    card.append(node("h3",title),box);
  }
  function line(...items) {
    const block=node("div",null,"detail-line");
    for (const item of items) if (item!=null) block.append(typeof item==="string"?node("span",item):item);
    return block;
  }
  function section(title,items,render,expanded=false) {
    if (!items.length) return;
    const details=node("details"), body=node("div"), more=button("Show more",fill);
    details.append(node("summary",title+" · "+fmt(items.length)),body);
    let n=0;
    function fill() {
      more.remove();
      const high=Math.min(n+20,items.length);
      while (n<high) body.append(render(items[n++]));
      if (n<items.length) body.append(more);
    }
    details.ontoggle=()=>{if (details.open&&!n) fill();};
    details.open=expanded;
    card.append(details);
  }
  function caseList(keys) {
    chips("Related cases",uniq(keys).map(k=>open("cases",k,first("cases",k).title)));
  }
  function recordsList(keys,title="Evidence") {
    section(title,uniq(keys),k=>{
      const r=record(k);
      return line(evidence(k),r?text(r.grade,r.title,r.path):"See the source table");
    });
  }
  function operations(id) {
    for (const r of group("operations",id,"native_id")) {
      sub("Verified operation",text(r.scope,r.mode,r.arguments,r.result));
      chips("Bounded contract",[evidence(r.finding),r.hook_names]);
    }
    section("Original function cards",group("roles",id,"native_id"),r=>
      line(evidence(r.id),text(r.role,hex(r.site),r.title,r.summary,r.inputs,r.returns,r.limits,r.unknowns)));
  }
  function graphCard(r) {
    const cross=byId(r.id);
    header(text(r.id,cross.alias,r.status),cross.role||"Role unknown",text(hex(r.start),hex(r.end)));
    if (r.start>r.end) note("Reversed listing bounds. Only the exact ID and start are usable.",true);
    chips("Start mapping",[open("entries",r.id,"Grade "+cross.grade+" · open comparison"),
      ...Object.keys(regions).filter(g=>cross[g]).map(g=>open("starts",cross[g],text(upper(g),cross[g]),g))]);
    caseList(caseIds("natives","native_id",r.id));
    operations(r.id);
    showTypeSites(r.id,"native_id");
    const hooks=group("locations",r.id,"jpn_owner");
    section("Sites with this JPN owner",hooks,h=>line(open("locations",h.owner,h.owner,h.region),
      text(upper(h.region),hex(h.pc),h.jpn_position)));
    const i=Number(r.id.slice(4)), calls=source("calls").rows;
    for (const [title,match,end] of [["Callers",3,0],["Callees",0,3]]) {
      const use=calls.filter(v=>v[match]===i);
      section(title,use,v=>line(native(v[end]?short(v[end]):null),
        text(hex(v[1])+" → "+hex(v[2]),v[end]?byId(short(v[end])).role:"Unknown owner")));
    }
    section("JPN evidence in this range",group("placements",r.id,"native_id"),p=>line(
      evidence(p.id),text(p.role,p.position,hex(p.address),record(p.id)?.title)));
    section("Fields with access or context links",group("access",r.id,"native_id"),showUse);
    note("The comparison uses exact starts. Calls are static JPN sites. Open a hook to see its actual regional PCs.",true);
    command("--trace --id "+r.id);
  }
  function caseCard(r) {
    header(text(r.id,r.outcome,...caseLinks(r.id,"stage")),r.title,r.mechanic);
    sub("Problem",r.problem); sub("Cause",r.cause); sub("Response",r.change);
    sub("Verification",r.verification); note(r.limits,true);
    const witnesses=group("natives",r.id,"case_id");
    chips("Native contexts",uniq(witnesses.map(n=>n.native_id)).map(id=>native(id)));
    section("Why these functions appear",witnesses,n=>line(native(n.native_id),evidence(n.record),
      text(n.basis,n.position,n.role,hex(n.address),n.via)));
    const callbacks=caseLinks(r.id,"hook");
    section("Release callbacks",callbacks,k=>line(open("locations",k),
      group("locations",k,"owner").map(h=>text(upper(h.region),hex(h.pc))).join("   ")));
    for (const [kind,title,target] of [["format","Format context","resources"],["extension","Storage","extensions"]]) {
      chips(title,caseLinks(r.id,kind).map(k=>open(target,k)));
    }
    chips("Assets and inputs",[...caseLinks(r.id,"asset"),...caseLinks(r.id,"input")]);
    for (const [kind,title] of [["implementation","Implementation"],["verification","Checks"],["guide","Read next"]]) {
      section(title,caseLinks(r.id,kind),s=>line(node("code",s)),kind==="guide");
    }
    const refs=caseLinks(r.id,"record");
    recordsList(refs,"Direct citations");
    const all=uniq(group("references",r.id,"case_id").map(t=>t.record));
    section("Fields",all.filter(k=>first("fields",k)),k=>line(open("fields",k),first("fields",k).name));
    chips("Corrections",all.filter(k=>first("issues",k,"earlier")).map(k=>open("issues",k)));
    command("--feature "+r.id);
  }
  function showUse(u) {
    return line(open("fields",u.id),evidence(u.record),u.native_id?native(u.native_id):null,
      text(u.relation,u.grade,upper(u.region),u.site?hex(u.site):null,u.position));
  }
  function fieldCard(r) {
    const obj=first("structure",r.structure,"structure");
    header(text(r.id,r.category,r.grade),r.name,text(r.owner,r.expression,r.storage));
    note(r.structure);
    chips("Recorded coordinates",Object.keys(regions).map(g=>label(upper(g),r[g])).filter(Boolean));
    sub("Meaning",r.description);
    sub("Representation",text(r.bytes?r.bytes+" bytes":null,r.mask==null?null:"Mask "+hex(r.mask),r.known_values));
    sub("Scope",text(r.place,r.scope,r.limits)); note(obj?.before_use,true);
    const used=linked(r.id), direct=new Set(["read","write","access"]);
    section("Recorded accesses",used.filter(u=>direct.has(u.relation)),showUse,true);
    section("Listed and format context",used.filter(u=>!direct.has(u.relation)),showUse);
    section("Other views",rows("views").filter(v=>v.src===r.id||v.dst===r.id),v=>
      line(open("fields",v.src===r.id?v.dst:v.src),text(v.relation,v.scope)),true);
    caseList(caseIds("references","record",r.record));
    chips("Follow this base",[evidence(r.record),open("fields",r.structure,"All fields on this base")]);
    recordsList((r.evidence||"").split(";"),"Sources");
    note(r.path);
    command("--trace --id "+r.id);
  }
  function hooksCard(r) {
    header(text(r.hook,r.phase),r.owner,text(upper(r.region),hex(r.pc),"Slot "+r.slot));
    note(text(r.component,r.unit));
    chips("Same release callback",group("locations",r.hook,"hook").map(h=>
      open("locations",r.owner,text(upper(h.region),hex(h.pc)),h.region)));
    caseList(caseIds("links","target",r.owner));
    chips("Evidence",[evidence(r.authority),...(r.jpn_owner?[native(r.jpn_owner)]:[])]);
    if (!r.jpn_owner) note("No Japanese program owner is assigned here.",true);
    for (const p of group("paths",r.hook,"hook").filter(a=>a.region===r.region)) {
      card.append(line(open("starts",hex(p.start),hex(p.start),r.region),
        text("Reachable at "+offset(p.displacement),"index "+p.ordinal+" of "+p.count,p.compare)));
    }
    sub("Offline startup controls","One guard mutation or SDK refusal per fresh profile. Slot numbers use this region's default registration order.");
    for (const t of group("refusals",r.hook,"hook").filter(a=>a.region===r.region)) {
      sub(t.test==="word"?"Guard word":"SDK refusal",text(t.effect,t.successful+" successful",
        "Refused "+hex(t.refused),"Blocked "+hex(t.blocked),"Absent "+(t.absent||"none"),"Removed "+(t.removed||"none")));
    }
    note("Multiple reachable starts can share a site. A successful installation does not verify play.",true);
    command("--hook "+r.owner+" --region "+r.region);
  }
  // These searches use only the embedded rows. A type ID is plain hex, a program address starts with 0x.
  const sameClass = (name,r) => group(name,r.class_name,"class_name").filter(t=>t.region===r.region);
  const numberOf = (n,word) => fmt(n)+" "+word+(n===1?"":"s");
  function typeFilter(q) {
    if (/^0x[0-9a-f]{1,8}$/.test(q)) {
      const pc=parseInt(q,16);
      const hits=new Set(group("typeSites",pc,"pc").map(s=>s.region+"/"+s.class_name));
      return r=>hits.has(r.region+"/"+r.class_name)||r.slot===pc||r.reader===pc;
    }
    if (/^j12-\d{5}$/.test(q)) {
      const hits=new Set(group("typeSites",upper(q),"native_id").map(s=>s.region+"/"+s.class_name));
      return r=>hits.has(r.region+"/"+r.class_name);
    }
    if (q.startsWith("parent=")) return r=>spaces(r.parent)===q.slice(7);
    if (rows("types").some(r=>spaces(r.class_name)===q||spaces(r.type_id)===q))
      return r=>spaces(r.class_name)===q||spaces(r.type_id)===q;
    return r=>spaces(r.class_name,r.parent,r.type_id,r.comparison,r.outcome,
      ...sameClass("creation",r).map(t=>text(t.status,t.repeat))).includes(q);
  }
  function slotFilter(q) {
    if (/^(?:0x[0-9a-f]{1,8}|[0-9a-f]{6,8})$/.test(q)) {
      const pc=parseInt(q,16);
      return r=>[r.slot,r.reader,r.target].includes(pc);
    }
    if (/^#\d+$/.test(q)) return r=>r.slot_index===Number(q.slice(1));
    const exact=rows("types").some(t=>spaces(t.class_name)===q);
    return r=>group("types",r.slot,"slot").some(t=>t.region===r.region&&
      (exact?spaces(t.class_name)===q:spaces(t.class_name).includes(q)));
  }
  function typeLink(r,title=r.class_name) {
    return open("types",r.class_name,title,r.region);
  }
  function showTypeSites(key,kind,region="") {
    const sites=group("typeSites",key,kind).filter(r=>!region||region===r.region);
    section("Registered types at this location",sites,
      r=>line(typeLink(r),text(upper(r.region),r.role,hex(r.pc))));
  }
  function slotCard(r) {
    header(text(upper(r.region),r.mode,"#"+r.slot_index),"Startup slot "+hex(r.slot),
      text("Reader "+hex(r.reader),"Target "+hex(r.target)));
    const types=group("types",r.slot,"slot").filter(t=>t.region===r.region);
    section("Registrations in call order",types.slice().sort((a,b)=>a.ordinal-b.ordinal),
      t=>line(typeLink(t),text("Call "+hex(t.call),t.type_id)),true);
    if (!types.length) note("This slot has no observed registration.",true);
    if (group("starts",r.target,"start").some(s=>s.region===r.region))
      chips("Structural survey",[open("starts",hex(r.target),"Target "+hex(r.target),r.region)]);
    command("--trace --address "+hex(r.slot)+" --region "+r.region);
  }
  function typeCard(r) {
    header(text(upper(r.region),r.type_id,r.comparison),r.class_name,
      text("Instance "+hex(r.size,1)+" bytes", "Parent "+(r.parent||"none"),"Flags "+r.flags));
    chips("Other builds",group("types",r.class_name,"class_name").filter(t=>t.region!==r.region)
      .map(t=>typeLink(t,text(upper(t.region),hex(t.size,1)+" bytes"))));
    const relatives=[];
    if (r.parent) relatives.push(open("types",r.parent,"Parent "+r.parent,r.region));
    if (group("types",r.class_name,"parent").some(t=>t.region===r.region))
      relatives.push(open("types","parent="+r.class_name,"Direct children",r.region));
    if (sameClass("resources",r).length) relatives.push(open("resources",r.class_name,"Resource methods",r.region));
    chips("Follow",relatives);
    chips("Startup",[open("slots",hex(r.slot),text("Slot "+r.slot_index,r.mode,hex(r.slot)),r.region),
      "Initializer "+hex(r.initializer), "Call "+hex(r.call)]);
    sub("Registration",text("Descriptor "+hex(r.descriptor),"Type table "+hex(r.type_table),
      "Parent descriptor "+hex(r.parent_descriptor)));
    sub("Allocation",text(r.outcome,"Factory "+hex(r.factory),
      r.request!=null?"Request "+hex(r.request):null,r.first_pc!=null?
      "First store "+hex(r.first_pc)+" at "+offset(r.first_offset)+" ("+numberOf(r.first_bytes,"byte")+")":null));
    const run=sameClass("creation",r)[0];
    if (run) {
      sub("Construction probe",text(run.status,numberOf(run.steps,"instruction"),"Last PC "+hex(run.last)));
      if (run.status==="returned") {
        sub("First request",text(numberOf(run.touched,"byte")+" touched","Table "+hex(run.vtable),
          run.constructor!=null?"Constructor "+hex(run.constructor):null));
        sub("Second request",text("Registration "+run.repeat,numberOf(run.second_steps,"instruction"),
          numberOf(run.second_touched,"byte")+" touched"));
      } else note("This synthetic path stopped before a verified return.",true);
    } else note("No complete construction test on this card. A first write establishes only that write.",true);
    section("Observed writes",sameClass("systemWrites",r),
      t=>line(text(t.phase,hex(t.pc),offset(t.offset),"Store "+offset(t.begin),numberOf(t.width,"byte"),hex(t.value))));
    section("Accessors",sameClass("accessors",r),
      t=>line(text("Getter "+hex(t.getter),"Cell "+hex(t.cell),t.observed)),true);
    section("Exact sites",sameClass("typeSites",r),
      t=>line(t.native_id?native(t.native_id):null,text(t.role,hex(t.pc))));
    section("Supplementary starts",sameClass("extraTypes",r),t=>
      line(text(t.role,hex(t.pc),t.prior_structure||"outside structural survey",
        t.support, "JPN "+hex(t.jpn),"USA "+hex(t.usa),"EUR "+hex(t.eur))),true);
    note("Supplementary routes are separate from the Japanese inventory. A pointer cell does not prove execution.",true);
    command('--native-type "' + r.class_name + '" --region '+r.region);
  }
  function resourceCard(r) {
    header(text(upper(r.region),r.type_id,r.population),r.class_name,text(r.signature,r.suffix));
    note(text("Descriptor "+hex(r.descriptor),"Table "+hex(r.vtable),r.size?"Size "+hex(r.size,1):null));
    if (sameClass("types",r).length) chips("Registration",[typeLink(r)]);
    const keys=[r.signature,r.suffix,r.class_name].filter(Boolean).map(k=>k.toLowerCase());
    const related=rows("links").filter(l=>l.relation==="format"&&keys.includes(l.target.toLowerCase()));
    caseList(related.map(l=>l.case_id));
    section("Methods",group("methods",r.class_name,"class_name").filter(m=>m.region===r.region),
      m=>line(evidence(m.record),m.native_id?native(m.native_id):null,text(m.method,hex(m.address),m.mapping_grade)),true);
    note("Read and cleanup are method identities. A particular file or all fields of its payload can still be unverified.",true);
    command("--resource "+r.class_name+" --region "+r.region);
  }
  function extensionCard(r) {
    header(text(r.layout,r.type),r.name,text(offset(r.offset),"Stride "+r.stride,"Count "+r.count));
    note(r.rule,true);
    caseList(caseIds("links","target",r.layout));
    chips("Evidence",[evidence(r.evidence)]);
    section("Layout · "+r.bytes+" bytes",group("extensions",r.layout,"layout"),
      t=>line(evidence(t.evidence),text(offset(t.offset),t.name,t.type,t.rule)),true);
    command("--resource "+r.layout);
  }
  function startCard(r) {
    header(text(upper(r.region),r.mode,r.evidence),hex(r.start),r.native_id?text(r.native_id,r.grade,byId(r.native_id).role):"No exact JPN row");
    showTypeSites(r.start,"pc",r.region);
    if (rows("slots").some(s=>s.region===r.region&&[s.target,s.reader].includes(r.start)))
      chips("Startup",[open("slots",hex(r.start),"View matching slots",r.region)]);
    sub("Traversal",text(numberOf(r.instructions,"instruction"),numberOf(r.blocks,"block"),numberOf(r.issues,"issue"),
      "Reach "+hex(r.low)+" to "+hex(r.high)));
    sub("Witnesses",text(numberOf(r.linked_sites,"link site"),r.first_link?hex(r.first_link):null,numberOf(r.table_slots,"slot"),r.first_slot?hex(r.first_slot):null));
    chips("Follow the evidence",[open("starts",r.family,r.family+" · compare shapes"),...(r.native_id?[native(r.native_id)]:[])]);
    sub("Starts in this group",text("JPN "+r.jpn_count,"USA "+r.usa_count,"EUR "+r.eur_count));
    const reached=group("paths",r.start,"start").filter(p=>p.region===r.region);
    section("Reachable release sites",reached,p=>line(open("locations",p.hook,
      group("locations",p.hook,"hook")[0].owner,r.region),text(hex(p.pc),p.compare)),true);
    note("Shape counts describe similar control flow. Bounds do not assign interior PCs, identify a unique function or prove a port.",true);
    command("--regional-starts --region "+r.region+" --address "+hex(r.start));
  }
  function issueCard(r) {
    header(text(r.earlier,r.decision,r.revision),r.title);
    sub("Earlier interpretation",r.assumption);
    const current=record(r.revision);
    sub("Current record",current?.claim); note(current?.limits,true);
    caseList(caseIds("references","record",r.revision));
    chips("Compare records",[evidence(r.earlier),evidence(r.revision)]);
    note(r.path); command("--trace --id "+r.earlier);
  }
  function recordCard(r) {
    header(text(r.id,r.kind,r.grade),r.title,r.claim);
    if (r.kind==="former") note("This statement is retained for correction history. Follow its revision before use.",true);
    sub("Scope",r.scope); sub("Method",r.method); note(r.limits,true);
    note(r.path);
    const fieldIds=group("fields",r.id,"record").map(f=>f.id);
    chips("Field records",fieldIds.map(k=>open("fields",k)));
    const revisions=rows("issues").filter(t=>t.revision===r.id||t.earlier===r.id);
    chips("Review history",revisions.map(t=>open("issues",t.earlier)));
    section("Locations",sites(r.id),p=>line(p.native_id?native(p.native_id):null,
      text(upper(p.region),hex(p.address),p.role,p.position)),true);
    section("Field use",group("access",r.id,"record"),showUse);
    section("Release callbacks",group("locations",r.id,"authority"),h=>
      line(open("locations",h.owner,h.owner,h.region),text(upper(h.region),hex(h.pc))));
    caseList(caseIds("references","record",r.id));
    if (r.sources) recordsList(r.sources.split(";"),"Sources");
    command("--trace --id "+r.id);
  }
  function command(tail) {
    card.append(copyButton("Copy query","python -B knowledge-base/query.py "+tail+" --json","command"));
  }
  function head(r) {
    switch (table) {
      case "graph":return [text(r.id,r.status,hex(r.start)),byId(r.id).role||byId(r.id).alias];
      case "cases":return [text(r.id,...caseLinks(r.id,"stage"),r.outcome),r.title];
      case "fields":return [text(r.id,r.grade,r.owner,r.expression),r.name];
      case "locations":return [text(upper(r.region),hex(r.pc),r.component),r.owner];
      case "types":return [text(upper(r.region),r.type_id,r.comparison),r.class_name];
      case "slots":return [text(upper(r.region),"#"+r.slot_index,r.mode),text(hex(r.target),numberOf(r.registrations,"registration"))];
      case "resources":return [text(upper(r.region),r.type_id,r.suffix),r.class_name];
      case "extensions":return [text(r.layout,offset(r.offset),r.type),r.name];
      case "starts":return [text(upper(r.region),r.mode,r.family,r.native_id,r.grade),text(hex(r.start),r.native_id?byId(r.native_id).role:"")];
      case "issues":return [text(r.earlier,r.decision,r.revision),r.title];
      case "records":return [text(r.id,r.kind,r.grade),r.title];
    }
  }
  function searchText(r) {
    switch (table) {
      case "graph":return byId(r.id).search+" "+r.status;
      case "cases":return spaces(...Object.values(r),...caseLinks(r.id,"stage"),
        ...group("links",r.id,"case_id").map(t=>t.target),
        ...group("tags",r.id,"case_id").map(t=>first(t.axis+"s",t.value)?.title));
      case "starts":return spaces(r.mode,r.evidence,r.family,r.native_id,r.native_id&&byId(r.native_id).role);
      case "locations":return spaces(r.owner,r.component,r.unit,r.hook,r.authority,r.phase,r.jpn_owner);
      case "fields":return spaces(r.name,r.record,r.id,r.structure,r.owner,r.scope,r.limits,r.description,r.storage,r.known_values);
      case "resources":return spaces(r.class_name,r.suffix,r.signature,r.type_id,r.population,"."+r.suffix);
      default:return spaces(...Object.values(r));
    }
  }
  function selected(r,filter,domainKey,terms) {
    if (table==="fields"&&domainKey) {
      if (!r[domainKey]||r[domainKey]==="U") return false;
    } else if (domainKey&&r.region!==domainKey) return false;
    if (filter) {
      if (table==="starts") {
        if (filter==="Unpaired"?r.native_id:r.mode!==filter) return false;
      } else if (r[axes[table]]!==filter) return false;
    }
    return terms.every(t=>t(r));
  }
  function searchTerms(value) {
    const words=value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const id="case."+words.join("-");
    if (table==="cases"&&first("cases",id)) return [r=>r.id===id];
    return words.map(term);
  }
  function term(q) {
    if (table==="types") return typeFilter(q);
    if (table==="slots") return slotFilter(q);
    if (table==="cases"&&/^q[0-9]+$/.test(q)) return r=>caseLinks(r.id,"stage").includes(upper(q));
    if (table==="resources"&&/^[0-9a-f]{8}$/.test(q)) return r=>upper(r.type_id)===upper(q);
    if ((table==="fields"||table==="extensions")&&/^\+?(0x)?[0-9a-f]{1,8}$/.test(q)&&
        (q.startsWith("+")||q.startsWith("0x")||/^[0-9]/.test(q))) {
      const n=parseInt(q.replace(/^\+/,""),16);
      return r=>domain.value?parseInt(r[domain.value],16)===n:r.offset===n;
    }
    if (/^(?:0x[0-9a-f]{1,8}|[0-9a-f]{6,8})$/.test(q)) {
      const n=parseInt(q,16);
      if (table==="graph") return r=>n===r.start||n>=r.start&&n<=r.end;
      if (table==="starts") return r=>n===r.start;
      if (table==="locations") return r=>n===r.pc;
      if (table==="records") return r=>sites(r.id).some(p=>p.address===n);
      if (table==="resources") return r=>group("methods",r.class_name,"class_name").some(
        m=>m.region===r.region&&m.address===n);
    }
    if (table==="records"&&rows("records").some(t=>t.id.toLowerCase()===q)) return r=>r.id.toLowerCase()===q;
    if (table==="starts"&&/^g\d+$/.test(q)) return r=>r.family===upper(q);
    if (table==="fields"&&first("fields",upper(q))) return r=>r.id===upper(q);
    if (table==="cases"&&first("cases",q)) return r=>r.id===q;
    return r=>searchText(r).includes(q);
  }
  const axes={cases:"outcome",graph:"status",fields:"category",locations:"component",
              types:"comparison",slots:"mode",resources:"population",extensions:"layout",issues:"decision",records:"kind"};
  const views={cases:caseCard,graph:graphCard,fields:fieldCard,locations:hooksCard,starts:startCard,
               types:typeCard,slots:slotCard,resources:resourceCard,extensions:extensionCard,issues:issueCard,records:recordCard};
  function renderList(focus=false) {
    const begin=Math.floor(activeIndex/sliceSize)*sliceSize;
    list.replaceChildren();
    for (let i=begin;i<Math.min(matches.length,begin+sliceSize);i++) {
      const [meta,title]=head(matches[i]);
      const b=button("",()=>{
        activeIndex=i;
        renderList(true);
      },"hit");
      b.append(node("div",meta,"meta"),node("div",title,"heading"));
      b.setAttribute("aria-current",String(i===activeIndex));
      list.append(b);
    }
    if (!matches.length) list.append(node("p","No matches. Try another term or clear the filters.","note"));
    el("range").textContent=matches.length?fmt(begin+1)+"–"+fmt(Math.min(matches.length,begin+sliceSize)):"0";
    el("result-count").textContent=fmt(matches.length)+(matches.length===1?" result":" results");
    el("previous").disabled=begin===0;
    el("more").disabled=begin+sliceSize>=matches.length;
    card.replaceChildren();
    if (matches.length) views[table](matches[activeIndex]);
    else note("This table has no result for that combination of filters.");
    if (focus) {
      if (window.innerWidth<=820) {
        card.focus({preventScroll:true});
        card.scrollIntoView({block:"start"});
      } else {
        list.querySelector("[aria-current=true]")?.focus({preventScroll:true});
      }
    }
  }
  function data() {
    return rows(table==="graph"?"entries":table);
  }
  function applySearch(n=0) {
    const queries=searchTerms(input.value);
    const region=domain.value, option=facet.value;
    matches=queries.length||region||option?data().filter(r=>selected(r,option,region,queries)):data();
    if (table==="cases"&&queries.length) {
      const words=input.value.trim().toLowerCase().split(/\s+/);
      const direct=matches.filter(r=>{
        const core=spaces(r.id,r.title,r.aliases,r.mechanic);
        return words.every(word=>core.includes(word));
      });
      if (direct.length) matches=direct;
    }
    activeIndex=Math.max(0,Math.min(matches.length-1,n));
    list.scrollTop=0;
    renderList();
  }
  function go(target,q="",region="",saved=null) {
    if (!saved&&table!=="entries") {
      stack.push({target:table,q:input.value,region:domain.value,option:facet.value,n:activeIndex});
      if (stack.length>60) stack.shift();
    }
    table=target;
    const legacy=target==="entries";
    for (const b of tab.children) b.setAttribute("aria-pressed",String(b.dataset.table===table));
    el("legacy").hidden=!legacy; el("explore").hidden=legacy;
    if (legacy) {
      if (q) {
        el("reset").click(); el("q").value=q; filter();
      }
    } else {
      back.disabled=!stack.length;
      input.value=q; input.placeholder=settings[table][0];
      el("tip").textContent=settings[table][1];
      domain.hidden=!["fields","locations","resources","starts","types","slots"].includes(table);
      domain.value=domain.hidden?"":region;
      const options=table==="starts"?["A32","Thumb","Unpaired"]:uniq(data().map(r=>r[axes[table]])).sort();
      facet.replaceChildren(new Option(table==="starts"?"All starts":"Any "+axes[table],""));
      for (const v of options) facet.append(new Option(v,v));
      facet.value=saved?.option||"";
      applySearch(saved?.n||0);
    }
    if (tab.getBoundingClientRect().top<0) tab.scrollIntoView();
  }
  back.onclick=()=>{
    const state=stack.pop();
    if (state) go(state.target,state.q,state.region,state);
  };
  for (const b of tab.children) b.onclick=()=>go(b.dataset.table);
  input.oninput=()=>applySearch();
  for (const control of [domain,facet]) control.onchange=()=>applySearch();
  el("clear-search").onclick=()=>{
    input.value=domain.value=facet.value="";
    applySearch(); input.focus();
  };
  for (const [key,inc] of [["previous",-1],["more",1]]) el(key).onclick=()=>{
    activeIndex=(Math.floor(activeIndex/sliceSize)+inc)*sliceSize;
    list.scrollTop=0;
    renderList();
    list.firstChild?.focus();
  };
  return id=>go("graph",id);
})();
