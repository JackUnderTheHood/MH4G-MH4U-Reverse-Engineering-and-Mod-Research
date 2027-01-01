// R2 private resource aliases and reversible placement changes. The three
// replay callbacks run at stage setup, room selection and enemy archive load.
// All paths are game-relative. The loader appends .arc and prefixes loc in 4U.
#include "replay_frame.hpp"
namespace CTRPluginFramework { namespace Flattened {
using U = u32;
struct Resource { const char* path; U bytes, hash; unsigned short map, room; };
#include "terrain_profile.inc"
static_assert(sizeof(files)/sizeof(*files)==43 && sizeof(tables)/sizeof(*tables)==2, "Full terrain profile");
static Hook owners[3];
static U requested, active, installed, problem;
static U read(const U& p) { return __atomic_load_n(&p,__ATOMIC_ACQUIRE); }
static void set(U& p,U v) { __atomic_store_n(&p,v,__ATOMIC_RELEASE); }
static bool refused() { return read(problem)!=0 && read(requested)!=0; }

// Only the scheduler reads RomFS. Check each affected room before committing
// the stage so a missing archive cannot send a hunter into half a map.
static bool fetch(const Resource& item,void* buffer,U bytes) {
    auto* file=reinterpret_cast<void* (*)()>(maker)();
    if(!file) return false;
    bool ok=false;
    if(reinterpret_cast<int (*)(void*,const char*,U)>(openFile)(file,item.path,0x11)==1 &&
       reinterpret_cast<U (*)(void*)>(fileSize)(file)==item.bytes &&
       reinterpret_cast<U (*)(void*,void*,U)>(readFile)(file,buffer,bytes)==bytes) {
        U h=2166136261u;
        auto* data=static_cast<const unsigned char*>(buffer);
        for(U i=0;i<bytes;++i) h=(h^data[i])*16777619u;
        ok=h==item.hash;
    }
    reinterpret_cast<void (*)(void*)>(destroy)(file);
    return ok;
}

static U rooms(U map) {
    U mask=0;
    for(const auto& f:files)
        if(f.map==map && f.room) mask|=1u<<f.room;
    return mask;
}
static bool complete(U map) {
    U first[23];
    for(const auto& f:files)
        if((!f.map || f.map==map) && !fetch(f,first,sizeof(first))) return false;
    return true;
}

// v005 quest members can outlive the parent archives. The edit tables contain
// only the reviewed, aligned position words. No whole quest is copied
// into the plugin. A table, once verified, also supports restoring a cached
// member on the next departure without depending on another successful read.
static U small[27248/4],large[32620/4],loaded[2];
static_assert(sizeof(small)==tables[0].bytes && sizeof(large)==tables[1].bytes, "Review v005 table size");
static bool writable(U p,U bytes) {
    if((p&3u) || p<0x01000000u || p>=0x40000000u || !bytes || bytes>0x40000000u-p) return false;
    MemInfo info;
    PageInfo page;
    constexpr U rw=MEMPERM_READ|MEMPERM_WRITE;
    return R_SUCCEEDED(svcQueryMemory(&info,&page,p)) && info.state!=MEMSTATE_FREE &&
           (info.perm&rw)==rw && info.base_addr<=p &&
           u64(p)+bytes<=u64(info.base_addr)+info.size;
}
static bool pointer(U p,U& out) {
    return p>=0x01000000u && p<0x40000000u && !(p&3u) && Process::Read32(p,out);
}
static bool positions(U* data,U map,U id,bool on) {
    U which=id>=10000u;
    U* p=which ? large : small;
    auto& desc=tables[which];
    if(!loaded[which]) {
        if(!on) return true;
        if(!fetch(desc,p,desc.bytes) || p[0]!=0x31544656u ||
           p[1]!=(which ? 179u : 126u)) return false;
        loaded[which]=1;
    }
    const U* end=p+desc.bytes/4;
    U count=p[1];
    p+=2;
    for(U i=0;i<count;++i) {
        if(end-p<7 || p[6]>50 || !p[6] || U(end-p)<7+3*p[6]) return false;
        if(p[0]!=id) { p+=7+3*p[6]; continue; }
        const U size=p[2], n=p[6];
        if(p[1]!=map || size<0xc8 || size>0x2800 || (size&3u) ||
           data[10]!=p[3] || data[11]!=p[4] || data[12]!=p[5] ||
           !writable(reinterpret_cast<U>(data),size)) return false;
        // Refuse unrelated edits or mixed baselines before writing any word.
        bool original=true,flat=true;
        const U* edits=p+7;
        for(U j=0;j<n;++j) {
            const U* e=edits+3*j;
            if((e[0]&3u) || e[0]<0xc8 || e[0]>size-4 || (j && e[0]<=e[-3])) return false;
            const U value=data[e[0]>>2];
            original &= value==e[1];
            flat &= value==e[2];
        }
        if(!original && !flat) return false;
        if(flat!=on) {
            for(U j=0;j<n;++j) {
                const U* e=edits+3*j;
                data[e[0]>>2]=e[on ? 2 : 1];
            }
        }
        return true;
    }
    return false;
}

static bool placements(U map,bool on) {
    if(!on && !loaded[0] && !loaded[1]) return true;
    U owner=0,res=0,quest=0,raw=0;
    if(!Process::Read32(manager,owner) || owner<0x01000000u || owner>0x3fff0000u ||
       !pointer(owner+0xad4c,quest) ||
       !pointer(owner+member,res)) return false;
    quest&=65535;
    bool needed=false;
    for(auto q:affected) if(q==quest) { needed=true; break; }
    if(!res) return !needed;
    if(res<0x01000000u || res>0x3fffff90u || !pointer(res+0x64,raw) || !writable(raw,0xc8)) return !needed;
    auto* data=reinterpret_cast<U*>(raw);
    if(data[0]!=0xa0 || data[1]!=0x35303076u) return !needed;
    const U id=data[0xc0/4]&65535u;
    if((data[0xc4/4]&255u)!=map || (needed && id!=quest)) return !needed;
    if(!needed) for(auto q:affected) if(q==id) { needed=true; break; }
    return !needed || positions(data,map,id,on);
}
static const char* chooseStage(U map) {
    const U mask=rooms(map);
    const bool wanted=read(requested)!=0;
    bool on=wanted && mask && complete(map);
    if(mask && !placements(map,on)) on=false;
    set(problem,mask && wanted && !on);
    set(active,on ? (mask<<8)|map : 0);
    return on ? "data\\vt\\m%02d" : nullptr;
}
extern "C" __attribute__((used,noinline))
void VftPolicy(SharedAdapter::ReplayFrame* f,U i) {
    const char* name=nullptr;
    if(read(installed)) {
        if(i==0) name=chooseStage(f->r[3]);
        else {
            const U current=read(active);
            if(i==2) {
                // Empty stages can bypass the stage format instruction.
                // Never leak the previous map selection into an unrelated load.
                U session=0,code=0;
                if(current && Process::Read32(world,session) && session>=0x01000000u &&
                   session<0x3ffff000u && pointer(session+0xc8c,code) &&
                   (code&255u)==(current&255u)) name="data\\vt\\em_data";
            } else {
                const U room=f->r[roomRegister];
                if(current && (current&255u)==f->r[3] && room<24 && (current&(256u<<room)))
                    name="data\\vt\\m%02da%02d";
            }
        }
    }
    // The replaced ADR in each image writes only r2. Keep all other state.
    f->r[2]=name ? reinterpret_cast<U>(name) : sites[i][2];
    f->next=sites[i][0]+4;
}
FRAME_REPLAY(VftStageReplay,0,VftPolicy)
FRAME_REPLAY(VftRoomReplay,1,VftPolicy)
FRAME_REPLAY(VftEnemyReplay,2,VftPolicy)

static bool install() {
    for(auto& g:guards) if(!SharedAdapter::NativeWord(g[0],g[1])) return false;
    void (*entries[])()={VftStageReplay,VftRoomReplay,VftEnemyReplay};
    for(U i=0;i<3;++i)
        if(!SharedAdapter::AttachReplay(owners[i],sites[i][0],sites[i][1],reinterpret_cast<U>(entries[i])))
        {
            while(i) owners[--i].Disable();
            return false;
        }
    set(installed,1);
    return true;
}
static void toggle(MenuEntry* e) {
    const bool on=!read(requested);
    set(requested,on);
    set(problem,0);
    e->Name()=on ? "Flattened Terrain [ON]" : "Flattened Terrain [OFF]";
    FeatureSettings::Changed(e,on);
}
static void append(PluginMenu& menu,bool native) {
    auto* entry=new MenuEntry("Flattened Terrain [OFF]",nullptr,toggle,"Takes effect when the next quest area loads.");
    FeatureSettings::Track(FeatureSettings::Id::FlattenedTerrain,entry,native && install());
    menu.Append(entry);
}
}}
