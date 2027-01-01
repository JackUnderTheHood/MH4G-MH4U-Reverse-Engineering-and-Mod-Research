"""Bounded ARM startup of a pinned v1.2.8 ELF. Only synthetic SDK services exist."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
import re
import struct

from entry_match import BASE, REGIONS, RODATA
from linked_model import Guest, HEAP, ARENA, u32
from native_index import ROOT, require

FRAMEWORK = "_ZN18CTRPluginFramework"
PRIVATE = FRAMEWORK+"12_GLOBAL__N_1L"
PATCH = FRAMEWORK+"12PatchProcessERNS_11FwkSettingsE"
MAIN = FRAMEWORK+"4mainEv"
TITLE = json.loads((ROOT.parent/"catalog/targets.json").read_text(encoding="utf8"))
SLOTS = 341
VISIBLE = (1 << 26)-1 ^ (1 << 7 | 1 << 13)
SETTINGS = ARENA+0x2000


def word(name):
    return str(len(name))+name+"E"


def number(region):
    return int(TITLE[region]["title_id"],16)


def catalog(region):
    """Read the declarative inventory, independent of the ARM installation order."""
    bank = json.loads((ROOT.parent/"catalog/hooks.json").read_text(encoding="utf8"))["regions"][region]
    rows = ([r for r in bank["meadow"] if r[0] not in bank["feedback7_remove"]]
            +bank["feedback7_add"]+bank["r2v128_add"])
    result = {int(r[0],16):tuple(r[2:]) for r in rows}
    require(len(rows)==len(result)==len({r[2] for r in rows})==(276 if region=="jpn" else 273)
            and all(site+4 not in result for site in result),"Overlapping regional inventory")
    return result


class Startup(Guest):
    """A fixed local program and linked plugin, with a fresh ARM CPU and no host I/O."""

    def __init__(self,pin,blob,stock):
        super().__init__(pin,blob)
        region = self.region
        require(hashlib.sha256(stock).hexdigest()==TITLE[region]["code_sha256"],"Unexpected game")
        self.stock = stock
        self.cpu.mem_map(BASE,(len(stock)+4095)&~4095,self.u.UC_PROT_READ)
        self.cpu.mem_write(BASE,stock)
        self.title = number(region)
        self.extent = RODATA[REGIONS.index(region)][0]-BASE
        self.syms = {n:p for n,p,_ in self.symbols}
        self.local = {n[5:]:p for n,p,_ in self.symbols if n.startswith(region+"__")}
        self.patch = self.syms[PATCH]
        self.main = self.syms[MAIN]
        self.life = self.syms[PRIVATE+word("lifecycle")]
        self.selected = self.syms[PRIVATE+word("selected")]
        table = self.syms[PRIVATE+word(region+"_checks")]
        self.witnesses = [self.word(table+8*i) for i in range(16)]
        require(len(set(self.witnesses))==16 and all(
            BASE<=s<=BASE+self.extent-4 and not s%4 and self.word(s)==self.word(table+8*i+4)
            for i,s in enumerate(self.witnesses)),"Invalid title fingerprint")
        self.initialize()

    def initialize(self):
        self.phase = "patch"
        self.pointer = HEAP
        self.files = {}
        self.handles = {}
        self.paths = []
        self.status_rows = []
        self.hooks = {}
        self.objects = []
        self.destructors = []
        self.install = {}
        self.tries = []
        self.enabled = []
        self.removed = []
        self.installed = {}
        self.active = {}
        self.refuse = None
        self.idle = True
        self.entries = {}
        self.arguments = {}
        self.labels = {}
        self.callbacks = []
        self.menus = 0
        self.identities = []
        self.reads = set()
        self.pause = False
        self.queries = []
        self.atlas = []
        self.memory = "rx"
        self.retries = 0
        self.constructors = []
        self.expected = []
        self.observer = None
        self.osd = []
        for r in REGIONS:
            if r+"_begin" not in self.syms:
                continue
            source = {p for n,p,_ in self.symbols if n.startswith(r+"___GLOBAL__sub_I_")}
            for i in range(self.syms[r+"_begin"],self.syms[r+"_end"],4):
                addr = self.word(i)
                require(addr in source,"Unexpected regional initializer")
                if r==self.region:
                    self.expected.append(addr)
                self.cpu.hook_add(self.u.UC_HOOK_CODE,self.track,begin=addr,end=addr)
        require(len(self.expected)==(15 if self.region=="jpn" else 13),"Initializer count")
        self.bind_services()

    def track(self,c,pc,size,_):
        self.constructors.append(pc)

    def display(self,op,p):
        require(p==self.local["BoxDrawDigits"],"Unexpected software callback")
        self.osd.append(op)
        return 1

    def reserve(self,n):
        p = self.pointer
        self.pointer += (max(n,1)+7)&~7
        require(self.pointer<=HEAP+0x400000,"Synthetic heap exhausted")
        return p

    def string(self,p):
        n = self.word(p+4)
        require(n<=4096,"Unexpected menu string")
        return self.get(self.word(p),n)

    def label(self,key,data):
        # The active ARM GNU library uses the C++11 string ABI.
        p = self.reserve(24)
        pointer = self.reserve(len(data)+1) if len(data)>15 else p+8
        self.put(p,u32(pointer)+u32(len(data))+u32(len(data)))
        self.put(pointer,data+b"\0")
        self.labels[key] = p

    def result64(self,n):
        self.cpu.reg_write(self.regs[1],n>>32)
        return n&0xffffffff

    def bind_services(self):
        # Intercept selected SDK entry addresses only. Run the game's plugin
        # logic, constructors, labels, comparisons and standard strings in ARM.
        for name,pc in self.syms.items():
            m = re.fullmatch(r"_ZNK?18CTRPluginFramework(4Hook|4File|9MenuEntry|10PluginMenu|10MenuFolder|7Process)(.+)",name)
            if m:
                tag,op = m.groups()
                handler = {"4Hook":self.hook,"4File":self.file,"9MenuEntry":self.menu,
                           "10MenuFolder":self.menu,"10PluginMenu":self.menu,"7Process":self.process}[tag]
                if not self.text[0]<=pc<self.text[1]:
                    continue
                if tag=="7Process" and not op.startswith(("10GetTitleIDEv","11GetTextSizeEv","6Read","5Read",
                                                           "5PauseEv","4PlayEm","8IsPausedEv")):
                    continue
                self.delegate(pc,lambda _,a,b,c,d,f=handler,t=tag,k=op:f(t,k,a,b,c,d))
        for name in ("_Znwj","_Znaj"):
            self.delegate(self.syms[name],lambda _,n,*args:self.reserve(n))
        for name in ("_ZdlPv","_ZdlPvj","_ZdaPv","_ZdaPvj"):
            if name in self.syms:
                self.delegate(self.syms[name],lambda *_:0)
        self.delegate(self.syms["__aeabi_atexit"],self.register)

        for op in ("3Run","4Stop"):
            entry = FRAMEWORK+"3OSD"+op+"EPFbRKNS_6ScreenEE"
            self.delegate(self.syms[entry],lambda _,p,*args,k=op:self.display(k,p))
        self.delegate(self.syms["svcQueryMemory"],self.query)
        self.delegate(self.syms["svcQueryProcessMemory"],self.query_other)
        self.delegate(self.syms["svcGetProcessInfo"],self.info)
        self.delegate(self.syms["svcConvertVAToPA"],self.translate)
        self.delegate(self.syms["svcFlushProcessDataCache"],lambda *_:0xffffffff if self.memory=="flush" else 0)
        self.delegate(self.syms[FRAMEWORK+"7Process9GetHandleEv"],lambda *_:7)

    def query(self,_,out,details,address,unused):
        self.queries.append(address)
        require(BASE<=address<BASE+self.extent and address%4096==0,"Unexpected page query")
        if self.memory in ("retry","services"):
            return 0xffffffff
        return self.page_info(out,details,address)

    def query_other(self,_,out,details,handle,address):
        require(handle==7 and address==self.queries[-1],"Memory query fallback")
        self.retries += 1
        return 0xffffffff if self.memory=="services" else self.page_info(out,details,address)

    def page_info(self,out,details,address):
        perm,state = {"deny":(0,4),"read":(1,4),"static":(1,3),"free":(5,0)}.get(self.memory,(5,4))
        self.put(out,struct.pack("<4I",address,4096,perm,state))
        self.put(details,u32(0))
        return 0

    def info(self,_,out,handle,kind,d):
        require(kind in (0x10005,0x10002),"Unexpected program query")
        self.put(out,struct.pack("<Q",BASE if kind==0x10005 else self.extent))
        return 0

    def translate(self,_,va,*args):
        delta = va-self.syms["NativeDigitAtlas"]
        require(0<=delta<540672 and delta%4096==0,"Unexpected atlas page")
        self.atlas.append(delta)
        if self.memory=="atlas":
            return 0
        if self.memory=="unaligned":
            return 0x24000001+delta
        if self.memory=="range":
            return 0x31000000+delta
        if self.memory=="gap" and delta==4096:
            return 0
        return 0x24000000+delta

    def register(self,_,obj,destructor,owner,unused):
        self.destructors.append((obj,destructor,owner))
        return 0

    def process(self,tag,op,p,out,c,d):
        if op=="10GetTitleIDEv":
            self.identities.append((self.phase,self.title))
            return self.result64(self.title)
        if op=="11GetTextSizeEv":
            return self.extent
        if op in ("5PauseEv","4PlayEm"):
            self.pause = op=="5PauseEv"
            return 0
        if op=="8IsPausedEv":
            return int(self.pause)
        size = {"6Read32EmRm":4,"6Read16EmRt":2,"5Read8EmRh":1}[op]
        self.reads.add((p,size))
        # A readable null player slot allows the gathering toggle before play.
        player = 0x0106c3f4 if self.region=="jpn" else 0x0108bb8c
        if p==player and size==4 and self.idle:
            self.put(out,u32(0))
            return 1
        if BASE<=p<=BASE+len(self.stock)-size:
            self.put(out,self.get(p,size))
            return 1
        return 0

    def hook(self,tag,op,obj,site,callback,post):
        if op in ("C1Ev","C2Ev"):
            self.objects.append(obj)
            return obj
        if op in ("10InitializeEmm","17InitializeForMitmEmm","20InitializeForSubWrapEmmm"):
            require(BASE<=site<=BASE+self.extent-4 and site%4==0 and
                    self.text[0]<=callback<self.text[1],"Bad hook request")
            if op.startswith("20"):
                require(post==(self.local["Tag1AfterWrapper"] if callback==self.local["Tag1BeforeWrapper"] else 0),
                        "Unexpected second handler")
            self.hooks[obj] = (site,callback)
            return obj
        if op=="8SetFlagsEm":
            return obj
        if op=="9IsEnabledEv":
            return int(obj in self.installed)
        if op=="6EnableEv":
            s,cb = self.hooks[obj]
            self.tries.append((s,cb,obj,self.phase))
            if s==self.refuse:
                return 4
            require(obj in self.objects and obj not in self.installed and s not in self.active,
                    "Repeated enable or unknown hook object")
            used = {n for _,_,n,_ in self.active.values()}
            require(len(used)<SLOTS,"No synthetic redirect slots")
            slot = next(n for n in range(SLOTS) if n not in used)
            # A modeled redirect is only read back by the plugin. The stock
            # mapping has no execute permission and no wrapper ever runs.
            address = 0x01e80000+12*slot
            self.active[s] = (cb,obj,slot,self.phase)
            self.installed[obj] = s
            self.install[s] = self.get(s,4)
            self.put(s,u32(0xea000000|((address-s-8)//4)))
            self.enabled.append((s,cb,obj,self.phase))
            return 0
        if op=="7DisableEv" or op.startswith("D"):
            if obj in self.installed:
                s = self.installed.pop(obj)
                self.removed.append(s)
                del self.active[s]
                self.put(s,self.install.pop(s))
            return 0
        raise ValueError("Unhandled hook operation "+op)

    def menu(self,tag,op,obj,b,c,d):
        if tag=="9MenuEntry":
            if op.startswith(("C1E","C2E")):
                self.entries[obj] = d if "PFvPS0_" in op else 0
                self.label(obj,self.string(b))
                return obj
            if op.startswith("4Name"):
                return self.labels[obj]
            if op.startswith("11GetMenuFunc"):
                return self.entries[obj]
            if op.startswith("6SetArg"):
                self.arguments[obj] = b
                return obj
            if op.startswith("6GetArg"):
                return self.arguments.get(obj,0)
            if op.startswith(("13CanBeSelected","11RefreshNote")):
                return obj
        if op=="3RunEv":
            self.menus += 1
            if self.observer:
                self.observer(self)
            return 0
        if op in ("8CallbackEPFvvE","pLEPFvvE"):
            self.callbacks.append(b)
            return obj
        if op.startswith(("C1E","C2E","D1E","D2E","6Append","20Synchronize")):
            return obj
        raise ValueError("Unhandled menu operation "+op)

    def file(self,tag,op,obj,b,c,d):
        if op.startswith(("C1E","C2E","D1E","D2E")):
            return obj
        if op.startswith("4Open"):
            path = self.string(b).decode()
            prefix = f"/luma/plugins/{number(self.region):016X}/"
            require(path.startswith(prefix),"Unexpected title directory")
            name = path[len(prefix):]
            self.paths.append(name)
            if name not in self.files:
                return 0xffffffff
            self.handles[obj] = [name,0]
            return 0
        if op.startswith("5Close"):
            self.handles.pop(obj,None)
            return 0
        if op.startswith("6IsOpen"):
            return int(obj in self.handles)
        name,pos = self.handles[obj]
        buf = self.files[name]
        if op.startswith("4Tell"):
            return self.result64(pos)
        if op.startswith("7GetSize"):
            return self.result64(len(buf))
        if op.startswith("4Seek"):
            require(c<=4096 and not d,"Unexpected seek")
            self.handles[obj][1] = c
            return 0
        require(c<=4096 and pos+c<=4096,"Unexpected file access")
        if op.startswith("4Read"):
            data = buf[pos:pos+c]
            self.put(b,data)
            self.handles[obj][1] += len(data)
            return 0
        if op.startswith("5Write"):
            data = self.get(b,c)
            if name=="MH4GMods-startup.txt":
                require(pos==0 and c==384,"Unexpected status size")
                self.status_rows.append(data)
            if len(buf)<pos+c:
                buf.extend(bytes(pos+c-len(buf)))
            buf[pos:pos+c] = data
            self.handles[obj][1] += c
            return 0
        raise ValueError("Unhandled file operation "+op)

    def before(self):
        self.phase = "patch"
        self.run(self.patch,SETTINGS,limit=1000000)
        if not hasattr(self,"cold"):
            self.cold = set(self.active)
        return self.word(self.life)

    def after(self):
        self.phase = "menu"
        self.run(self.main,limit=1000000)
        return self.word(self.life)

    def start(self,name):
        return self.local[FRAMEWORK+"9StartMenuL"+word(name)]

    def poll(self,ticket=0):
        require(self.word(self.start("ready")) and self.local["StartModPump"] in self.callbacks,
                "Menu callback unavailable")
        self.put(self.start("refresh"),u32(1))
        self.put(self.start("request"),u32(ticket))
        self.run(self.local["StartModPump"],limit=500000)
        require(not self.pause and not self.word(self.start("request")),"Unfinished request")
        return tuple(self.word(self.start(k)) for k in ("available","enabled","refused","unsaved"))

    def valor(self):
        return [self.run(self.local["_ZN7ValorED6ChoiceEb"],i) for i in (0,1)]+[
            self.run(self.local["_ZN7ValorED"+str(len(k))+k+"Ev"]) for k in
            ("StockLight","SpinLight","PhialLight","RedMode","ArtsEnabled")]
