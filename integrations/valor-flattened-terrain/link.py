"""Relink verified Valor and Flattened Terrain pilots for Azahar and Luma3DS.

The gameplay implementations stay in their respective component directories.
Only the zero-initialized storage is shared by the three Azahar profiles.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from integration import VerifiedStages, checked, work_area
from stage import digest as sha, outside, read_json as load, require

BASE = 0x100000
ALL_REGIONS = ("jpn", "usa", "eur")


def read(p, pin=None):
    return checked(p, pin) if pin else p.read_bytes()


def text(p):
    return read(p).decode("utf-8-sig")


def put(p, data):
    require(p.resolve().is_relative_to(WORK), "Output outside the link directory")
    if isinstance(data, str):
        data = data.encode("utf-8")
    p.write_bytes(data)
    return sha(data)


def record(p, obj):
    return put(p, json.dumps(obj, sort_keys=True, indent=2) + "\n")


def replace(s, a, b):
    require(s.count(a) == 1, "Unexpected SDK linker script")
    return s.replace(a, b)


def word(b, a):
    return struct.unpack_from("<I", b, a - BASE)[0]


def select_hooks(bank, profile, stock):
    rows = bank["meadow"]
    if profile in ("feedback7", "r2v128"):
        rows = [r for r in rows if r[0] not in bank["feedback7_remove"]] + bank["feedback7_add"]
    if profile == "r2v128":
        rows = rows + bank["r2v128_add"]
    inventory = {}
    for site, original, symbol, phase, component, obj in rows:
        require(site not in inventory, f"Conflicting owners at {site}")
        addr = int(site, 16)
        require(BASE <= addr <= BASE + len(stock) - 4 and not addr % 4, f"Invalid native site at {site}")
        actual = word(stock, addr)
        matches = ("sha256:" + sha(struct.pack("<I", actual)) == original
                   if original.startswith("sha256:") else actual == int(original, 16))
        require(matches, f"Changed native instruction at {site}")
        inventory[site] = symbol
    return inventory


def configure_paths():
    global DEV, TOOL, SDK_CXX, RUNTIME, GCC
    DEV=SDK/'vendor/devkit-libs/opt/devkitpro'
    TOOL=DEV/'devkitARM'
    SDK_CXX=TOOL/'arm-none-eabi/include/c++/15.1.0'
    RUNTIME=TOOL/'arm-none-eabi/lib/armv6k/fpu'
    GCC=TOOL/'lib/gcc/arm-none-eabi/15.1.0/armv6k/fpu'


FLAGS=['-march=armv6k','-mtune=mpcore','-mfpu=vfp','-mfloat-abi=hard','-marm','-mtp=soft']
SDK_FILES=['hook_flags.o','assets.o']
TYPES=['.preinit_array','.fini_array','.ctors','.dtors','.tbss','.tdata']
KEEP={'__wrap__ZN18CTRPluginFramework11Preferences12LoadSettingsEv','hidShouldUseIrrst'}
PATCH='_ZN18CTRPluginFramework12PatchProcessERNS_11FwkSettingsE'
RUN='_ZN18CTRPluginFramework4mainEv'
TAG='MH4-Valor-Regional'
def directory(tag='preview'):
    return PRIMARY/tag

def tool(name):return ARM/('arm-none-eabi-'+name+'.exe')
def execute(d,args):
    res=subprocess.run(args,cwd=d,capture_output=True)
    if res.returncode:
        put(d/'last_error.log',res.stdout+res.stderr)
        raise ValueError(f'{args[0]} failed\n'+(res.stdout+res.stderr).decode("utf-8","replace")[-2300:])
    return res.stdout.decode('utf8','replace')

def section_table(file):
    b=read(file)
    assert b[:7]==b'\x7fELF\x01\x01\x01' and struct.unpack_from('<H',b,18)[0]==40
    off=struct.unpack_from('<I',b,32)[0]
    width,num,strings=struct.unpack_from('<HHH',b,46)
    tables=[struct.unpack_from('<10I',b,off+i*width)for i in range(num)]
    def label(t):
        idx=tables[strings][4]+t[0]
        return b[idx:b.index(0,idx)].decode()
    for t in tables:
        yield label(t),dict(kind=t[1],flags=t[2],addr=t[3],offset=t[4],size=t[5],align=t[8])

def identity():
    # These distributed ARM witnesses select a build, never a feature owner.
    # Keep plugin hook words out of identification so independent preimage
    # failures (notably the 39 Q9 routes) still reach their own rollback logic.
    game = PILOTS.stock
    occupied=set()
    for k in REGIONS:
        occupied.update(int(x,16)+d for x in INVENTORY[k] for d in range(-0x80,0x84,4))
    minimum=min(META[k]['text_bytes'] for k in REGIONS)
    witnesses=[]
    for i in range(16):
        pos=BASE+((minimum*(i*2+1)//32)&~3)
        for off in range(0,0x4000,4):
            a=pos+off
            if a in occupied:continue
            words=[word(game[k],a)for k in REGIONS]
            if (len(set(words))==3 and all(q>=0x10000000 and q<0xf0000000 for q in words)
                and all(b.count(struct.pack('<I',q))<128 for b,q in zip(game.values(),words))):
                witnesses.append(a)
                break
        else:raise ValueError(i)
    return {k:{a:word(game[k],a)for a in witnesses}for k in REGIONS}

def header(checks):
    content=[]
    rows=[]
    for r in REGIONS:
        content.append(f'''extern "C" {{
extern Initializer const {r}_begin[],{r}_end[];
void {r}_patch(FwkSettings&) asm("{r}__{PATCH}");
int {r}_main() asm("{r}__{RUN}");
}}
static constexpr Check {r}_checks[] = {{''')
        for a,x in checks[r].items():content.append('    {0x%08xu,0x%08xu},'%(a,x))
        content.append('};')
        rows.append('    {0x%sULL,%du,%s_checks,%du,%s_begin,%s_end,%s_patch,%s_main},'%
                    (META[r]['title'],META[r]['text_bytes'],r,len(checks[r]),r,r,r,r))
    return '\n'.join(content+['static constexpr Profile profiles[] = {']+rows+['};',''])

def profile_bank(d,r,tag):
    root=PILOTS.output(r)
    meta=load(root/'build.json')
    files=meta["artifacts"]
    require(files == PILOTS.artifacts[r], 'Pilot changed during link')
    objects=[root/k for k in files if k.endswith('.o') and k not in SDK_FILES]
    for k,v in files.items():
        read(root/k,v)
        if k in SDK_FILES:read(PILOTS.output(REGIONS[0])/k,v)
    # The linker reserves a single .bss range sized to the largest region.
    # Retain section-relative symbols and alignment, including local anchors.
    init=f'.initial_{r}'
    area=f'.pool_{r}'
    partial=d/f'{r}.ld'
    obj=d/f'{r}.partial.o'
    bank=d/f'{r}.o'
    put(partial,f'''SECTIONS {{
  {init} : {{ KEEP (*(.init_array)) }}
  {area} 0 (NOLOAD) : {{ *(.bss) *(.bss.*) *(.gnu.linkonce.b*) *(COMMON) }}
}}
''')
    execute(d,[tool('ld'),'-r','-T',partial,'-o',obj,*objects])
    sections=dict(section_table(obj))
    assert not any(x in sections and sections[x]['size']for x in TYPES)
    assert sections[area]['kind']==8 and sections[area]['flags']&3==3
    assert sections[init]['size']==(60 if r=='jpn' else 52),sections[init]
    assert not any(x.startswith(('.bss','.init_array'))and v["size"]for x,v in sections.items())
    # Use distinct names for both local diagnostic symbols and public callbacks.
    # Undefined symbols still refer to the single shared SDK and digit atlas.
    raw=execute(d,[tool('nm'),'--defined-only',obj])
    private={x[-1]for line in raw.splitlines() if len(x:=line.split())==3
             and x[1] not in ("a","A") and not x[-1].startswith(('.','$'))}
    if r==REGIONS[0]:private-=KEEP  # One set of global callbacks.
    assert {PATCH,RUN}<=private
    nmfile=d/f'{r}.symbols'
    put(nmfile,''.join(f'{n} {r}__{n}\n' for n in sorted(private)))
    execute(d,[tool("objcopy"),'--redefine-syms',nmfile,obj,bank])
    # Check that no ordinary SDK reference got renamed by a same-name definition.
    before=execute(d,[tool('nm'),'-u',obj])
    after=execute(d,[tool('nm'),'-u',bank])
    assert sorted(before.splitlines())==sorted(after.splitlines())
    return dict(bss=sections[area]['size'],alignment=sections[area]['align'],
                initializers=sections[init]['size']//4,privates=len(private),
                object=sha(read(bank)),map=sha(read(nmfile)),pilot=files['MH4GMods.elf'])

def script(d,stats):
    p=SDK/'vendor/ctrpf/TestPlugin/3gx.ld'
    read(p,'9fe6384de2d41b04cf484210a04be18d63a4c0b1bc34a227e8ca4012aff2b1c5')
    s=text(p)
    init='\n'.join(f'        {r}_begin = .; KEEP(*(.initial_{r})) {r}_end = .;' for r in REGIONS)
    s=replace(s,'*(.data.*)','*(.data.*)\n        . = ALIGN(4);\n'+init)
    align=max(v['alignment']for v in stats.values())
    size=max(v["bss"] for v in stats.values())
    assert align and align&(align-1)==0 and align<=4096
    reserve = f". += {size};" if len(REGIONS) > 1 else f"KEEP(*(.pool_{REGIONS[0]}))"
    s=replace(s,'*(.dynbss)',f'''*(.dynbss)
        . += 4; /* Shared startup sentinel before the private banks. */
        . = ALIGN({align});
        __regional_pool = ABSOLUTE(.);
        {reserve}
        __regional_end = ABSOLUTE(.);''')
    if len(REGIONS) == 1:
        put(d/"regional.ld", s)
        return
    # Non-loadable symbols give each profile the same zero-filled VMA. The
    # parent .bss in PT_LOAD alone allocates this memory and clears it once.
    markers='\n'.join(f'''    .pool_{r} __regional_pool (NOLOAD) : {{ KEEP(*(.pool_{r})) }} :NONE
    ASSERT(SIZEOF(.pool_{r}) == {stats[r]["bss"]}, "Inconsistent regional storage")
    ASSERT(ADDR(.pool_{r}) + SIZEOF(.pool_{r}) <= __regional_end, "Pool overflow")'''for r in REGIONS)
    idx=s.rindex('}')
    put(d/'regional.ld',s[:idx]+markers+'\n'+s[idx:])

def compile_gate(d):
    args=[tool('g++'),*FLAGS,'-I',str(d)]
    for p in (SDK/'vendor/ctrpf-sdk/include',SDK/'vendor/ctrpf/Library/include',SDK_CXX,
              SDK_CXX/'arm-none-eabi/armv6k/fpu',SDK_CXX/'backward',TOOL/'arm-none-eabi/include',DEV/'libctru/include'):
        args+=['-isystem',str(p)]
    execute(d,[*args,'-nostdinc++','-D__3DS__','-std=gnu++11','-Os','-Wall','-Wextra','-Werror','-fno-rtti',
               '-fno-exceptions','-ffunction-sections','-fdata-sections','-mword-relocations','-c',HERE/'dispatcher.cpp','-o','dispatcher.o'])

def link(d,tag,extra=()):
    native=PARENT/'source/native123'
    targets=sorted({b["target"] for b in load(native/'legacy/provenance.json')["native_branches"]if not b["internal"]})
    defines=[f"-Wl,--defsym,game_{t:08x}=0x{t:08x}"for t in targets]
    required=set(re.findall(r"-u,(\w+)",text(PARENT/"build.py")))
    assert "SharedAdapterSetHookContext" in required
    roots=['-Wl,-u,SharedAdapterSetHookContext']
    for r in REGIONS:
        roots+=['-Wl,-u,'+r+'__'+name for name in sorted(required)if name!="SharedAdapterSetHookContext"]
    objects=['dispatcher.o',*[r+'.o'for r in REGIONS],*[PILOTS.output(REGIONS[0])/k for k in SDK_FILES]]
    elf=d/(TAG+'.elf')
    execute(d,[tool("g++"),*FLAGS,'-nostdlib','-T','regional.ld','-Wl,-Map=regional.map',*extra,*['-Wl,--wrap=sslcInit', '-Wl,--wrap=sslcGenerateRandomData', '-Wl,--wrap=sslcExit', '-Wl,--wrap=gspExit', '-Wl,--wrap=acInit', '-Wl,--wrap=acExit', '-Wl,--wrap=amInit', '-Wl,--wrap=amExit', '-Wl,--wrap=ncsndInit', '-Wl,--wrap=ncsndExit', '-Wl,--wrap=_ZN18CTRPluginFramework15SoundEngineImpl17InitializelibcwavEv', '-Wl,--wrap=_ZN18CTRPluginFramework15SoundEngineImpl21SetVaToPaConvFunctionEPFmPKvE', '-Wl,--wrap=_ZN18CTRPluginFramework15SoundEngineImpl14NotifyAptEventE12APT_HookType', '-Wl,--wrap=_ZN18CTRPluginFramework15SoundEngineImpl20InitializeMenuSoundsEv', '-Wl,--wrap=_ZN18CTRPluginFramework15SoundEngineImpl15ClearMenuSoundsEv', '-Wl,--wrap=_ZN18CTRPluginFramework11SoundEngine13PlayMenuSoundENS0_5EventE', '-Wl,--wrap=srvInit', '-Wl,--wrap=srvExit', '-Wl,--wrap=fsInit', '-Wl,--wrap=fsExit', '-Wl,--wrap=cfguInit', '-Wl,--wrap=cfguExit', '-Wl,--wrap=hidInit', '-Wl,--wrap=hidExit'],
        '-Wl,--wrap=_ZN18CTRPluginFramework11Preferences12LoadSettingsEv',
        '-Wl,-z,noexecstack,--gc-sections',*roots,*defines,GCC/'crti.o',GCC/'crtbegin.o',*objects,
        '-Wl,--start-group',SDK/'vendor/ctrpf-sdk/lib/libctrpf.a',DEV/'libctru/lib/libctru.a',
        *(RUNTIME/name for name in ('libstdc++.a','libsupc++.a','libm.a','libc.a','libsysbase.a')),
        GCC/'libgcc.a','-Wl,--end-group',GCC/'crtend.o',GCC/'crtn.o','-o',elf])
    recipe=runpy.run_path(str(PARENT/'build.py'))
    patched=recipe['patch_hook_entry'](elf)
    return elf,patched,recipe

def build(tag='preview'):
    d=directory(tag)
    d.mkdir(parents=True,exist_ok=True)
    checks = {r: CHECKS[r] for r in REGIONS}
    put(d/'profiles.inc',header(checks))
    stats = {r: profile_bank(d, r, tag) for r in REGIONS}
    record(d/'objects.json',stats)
    script(d,stats)
    compile_gate(d)
    elf,patched,recipe=link(d,tag)
    plugin=d/(TAG+'.3gx')
    symbols=recipe['elf_symbols'](elf)
    mem_lo,mem_hi=symbols['__regional_pool'],symbols['__regional_end']
    assert symbols['__bss_start__']<=mem_lo<mem_hi<=symbols['__bss_end__']
    sections=dict(section_table(elf))
    assert sections[".bss"]["kind"]==8
    for r in REGIONS:
        assert symbols[r+'_end']-symbols[r+'_begin']==stats[r]['initializers']*4
        if len(REGIONS) == 1:
            pool = dict(section_table(d / (r + ".o")))[".pool_" + r]
            assert mem_hi - mem_lo == pool["size"]
        else:
            pool = sections[".pool_" + r]
            assert pool["addr"] == mem_lo
        assert pool["kind"] == 8 and pool["size"] == stats[r]["bss"]
        assert mem_lo % stats[r]["alignment"] == 0
        for owner in INVENTORY[r].values():
            assert r + "__" + owner in symbols, owner
    targets=[int(META[r]['title'][-8:],16)for r in REGIONS]
    info='Author: Valor Charge Blade\nVersion:\n  Major: 1\n  Minor: 2\n  Revision: 7\nTargets:\n'
    info+=''.join('  - 0x%08X\n'%t for t in targets)
    info+='''Title: Valor Charge Blade + Flattened Terrain
Summary: MH4G JPN v1.2 | MH4U USA and EUR v1.1 | Modernized v1.3
Description: |
  Valor v1.2.7 with Flattened Terrain 0.12.8. Open START > Mod for plugin settings.
Compatibility: Any
MemorySize: 10MiB
UsePrivateMemory: false
'''
    if len(REGIONS) == 1:
        label = {"jpn":"MH4G JPN 1.2", "usa":"MH4U USA 1.1", "eur":"MH4U EUR 1.1"}[REGIONS[0]]
        info = info.replace("MH4G JPN v1.2 | MH4U USA and EUR v1.1 | Modernized v1.3", label+" | Modernized v1.3 | Luma3DS 5 MiB")
        info = info.replace("10MiB", "5MiB")
    if PILOTS.profile == "r2v128":
        info = info.replace("Revision: 7", "Revision: 8").replace("v1.2.7", "v1.2.8")
    header_hash = put(d/"regional.plgInfo", info)
    packer=SDK/'vendor/3gxtool/opt/devkitpro/tools/bin/3gxtool.exe'
    # Azahar maps the declared block. Its old 5 MiB default cannot fit CTRPF's
    # frame buffers, normal arena and the stock 1 MiB internal allocation.
    # Keep the SDK intact. Remove the optional file-only symbol trailer.
    report=execute(d,[packer,'-s','-d',elf,'regional.plgInfo',plugin])
    put(d/'packing.log',report)
    data=read(plugin)
    assert data[:8]==b'3GX$0002'
    count,offset=struct.unpack_from('<II',data,0x80)
    assert count == len(REGIONS) and list(struct.unpack_from('<' + str(count) + 'I',data,offset)) == targets
    assert struct.unpack_from('<I',data,0x30)[0] == (0x23 if count == 1 else 0x2b)
    capacity = (5 if count == 1 else 10) << 20
    assert struct.unpack_from('<3I',data,0x88)==(0,0,0)
    total=symbols['__bss_end__']-0x7000000
    result=dict(profiles=stats,targets=[META[r]['title'] for r in REGIONS],elf=sha(read(elf)),plugin=sha(data),bytes=len(data),
                memory=dict(start=hex(mem_lo),end=hex(mem_hi),pool=mem_hi-mem_lo,
                            saved=sum(v['bss']for v in stats.values())-(mem_hi-mem_lo),
                            end_bss=hex(symbols['__bss_end__']),image_until_bss_end=total,declared_block=capacity,remaining_before_runtime=capacity-total),
                fingerprint={k:{hex(a):hex(v)for a,v in values.items()}for k,values in checks.items()},
                header_sha256=header_hash,dispatcher=sha(read(HERE/'dispatcher.cpp')),sdk_redirect=patched)
    record(d/"build.json", result)
    return result


def main():
    global PILOTS, WORK, PARENT, SDK, ARM, DEV, TOOL, SDK_CXX, RUNTIME, GCC
    global META, INVENTORY, REGIONS, PRIMARY, PROGRAM, RELEASE, CHECKS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("meadow", "feedback7", "r2v128"), required=True)
    for option in ("--config", "--stages", "--out"):
        parser.add_argument(option, type=Path, required=True)
    args = parser.parse_args()
    require(__debug__, "Use normal Python with assertions enabled")
    WORK = outside(args.out)
    PILOTS = VerifiedStages(args.config, args.stages, args.profile, ALL_REGIONS)
    SDK, ARM = PILOTS.sdk, PILOTS.arm
    configure_paths()
    PARENT = PILOTS.directory("jpn")
    target_file = "source/native123/legacy/provenance.json"
    jpn = PILOTS.catalog.index["stages"][args.profile + "-jpn"]
    checked(PARENT / target_file, jpn["sources"][target_file])
    RELEASE = load(HERE / "releases.json")
    hooks = load(ROOT / "catalog/hooks.json")["regions"]
    META, INVENTORY = {}, {}
    for r in ALL_REGIONS:
        META[r] = {"title": PILOTS.catalog.targets[r]["title_id"], "text_bytes": RELEASE["text_bytes"][r]}
        INVENTORY[r] = select_hooks(hooks[r], args.profile, PILOTS.stock[r])
        expected = 237 if r == "jpn" and args.profile == "feedback7" else 235
        if args.profile == "r2v128":
            expected = 276 if r == "jpn" else 273
        require(len(INVENTORY[r]) == expected and len(set(INVENTORY[r].values())) == expected,
                f"Unexpected hook count for {r}")
    REGIONS = ALL_REGIONS
    CHECKS = identity()
    require({r: {hex(a): hex(v) for a, v in rows.items()} for r, rows in CHECKS.items()}
            == RELEASE["identity"], "Identity witnesses changed")
    work_area(WORK)
    results = {}
    for mode in ("universal", *ALL_REGIONS):
        label = args.profile + "-" + mode
        PRIMARY = WORK / mode
        PROGRAM = RELEASE["variants"][label]
        checked(HERE / "dispatcher.cpp", PROGRAM["dispatcher"])
        REGIONS = ALL_REGIONS if mode == "universal" else (mode,)
        result = build()
        for key in PROGRAM:
            require(result[key] == PROGRAM[key], f"{label} differs at {key}. See {mode}/preview/build.json")
        print(f"{label}: verified ELF, plugin and regional banks, 3GX {result['plugin']}")
        results[label] = result
    record(WORK / "verification.json", results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, AssertionError) as error:
        sys.exit(f"link: {error}")
