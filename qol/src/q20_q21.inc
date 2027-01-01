// JPN v1.2. Execute in the native HUD and result threads only.
#include "replay_frame.hpp"
namespace QoL { namespace Actions {
using namespace CTRPluginFramework;
using Frame = SharedAdapter::ReplayFrame;
extern "C" volatile unsigned int* hidSharedMem;
extern "C" unsigned StartMenuLocale();
static std::atomic<bool> targetOn{false}, rewardsOn{false};
template<class T> static inline T& at(u32 p, unsigned offset = 0) {
    return *reinterpret_cast<T*>(p + offset);
}
static bool object(u32 p) { return p >= 0x08000000 && p < 0x3fff0000 && !(p & 3); }
static constexpr u32 hud = 0x01062ed4;
static bool held, edge;

extern "C" __attribute__((used,noinline))
void Q20PanelPolicy(Frame* f, unsigned) {
    // Replay MOVS r6,r0. An unshifted register preserves C and V.
    u32 mode = f->r[0];
    const bool down = hidSharedMem && (hidSharedMem[7] & 0x1000);
    const bool local = targetOn.load(std::memory_order_acquire) && f->r[5] == hud
        && object(f->r[7]) && f->r[7] == at<u32>(0x106c3f4);
    edge = local && down && !held;
    held = down;
    // Mode 1 runs native target maintenance with touch disabled. Preserve
    // the two in-game gates between this site and the target transaction.
    if (local && !mode && (edge || at<u8>(hud,0x274) || at<u8>(hud,0x275))) mode = 1;
    f->r[6] = mode;
    f->cpsr = (f->cpsr & 0x3fffffff) | (mode & 0x80000000) | (mode ? 0 : 0x40000000);
    f->next = 0xb7e5f8;
}

static bool eligible(u32 camera, u32 area, unsigned i) {
    if (at<u8>(hud,0x26e + i) & 0xe0) return false;
    const auto actor = reinterpret_cast<u32(*)(u32,unsigned)>(0xbe9ac4)(camera,i);
    if (!object(actor)) return false;
    const u32 body = at<u32>(actor,0xe28);
    return object(body) && at<u8>(body,0x14c) == area && at<int>(body,0x3e8) > 0
        && !reinterpret_cast<u32(*)(u32)>(0x936e58)(actor) && at<u8>(body,0x7eec)
        && reinterpret_cast<u32(*)(u32)>(0x8ff988)(actor);
}

extern "C" __attribute__((used,noinline))
void Q20TargetPolicy(Frame* f, unsigned) {
    f->r[12] = 0;
    f->next = 0xb771b0;
    if (!edge) return;
    edge = false;
    if (!targetOn.load(std::memory_order_acquire) || f->r[5]!=hud || f->r[9]!=0x1037c1c) return;
    const u32 cam = at<u32>(0x1037c1c), zone = at<u32>(0xf976b8);
    // Both roots are engine singletons already in use by this call path.
    if (!cam || !zone || ((cam|zone)&3)) return;
    const unsigned current = at<u8>(cam,0xed5), area = at<u32>(zone,0xc90);
    if (current > 2 || area > 255) return;
    const bool a = eligible(cam,area,0), b = eligible(cam,area,1);
    if (!a && !b) return;
    // Only change the two native requests after the game saves its comparison
    // copy. The game owns the camera id, sounds, identity changes and L input.
    const unsigned next = a && current != 1 ? 1 : b && current != 2 ? 2 : 0;
    at<u8>(hud,0x274) = next == 1;
    at<u8>(hud,0x275) = next == 2;
}
FRAME_REPLAY(Q20PanelReplay,0,Q20PanelPolicy)
FRAME_REPLAY(Q20TargetReplay,0,Q20TargetPolicy)

// Use the existing three-row and two-row ui012 layouts as a single list.
// Only the four actions that accept outstanding items participate in navigation.
// The game's native empty-grid branch is the sole route to Finish.
static constexpr u32 panel = 0x107de84;
static constexpr u32 showLayer = 0xace240, showGroup = 0xd757e4, refresh = 0xacfa2c;
static constexpr u32 tintText = 0xac9d84, setLabel = 0x595330, setText = 0xacdd50;
static constexpr u32 isEmpty = 0xa9da28;
struct View {
    u32 owner;
    u8 kind;
    bool bulk, shifted, ready;
};
static View view;
static bool active(u32 p) {
    return rewardsOn.load(std::memory_order_acquire) && p && p==view.owner &&
        at<u8>(p,4)==view.kind && view.kind>=1 && view.kind<=2 && at<u8>(p,5)==1;
}
static u32 node(u32 offset) {return at<u32>(panel+offset,4);}
static u32 model(u32 ptr) {return at<u32>(ptr,8);}
static bool validNode(u32 n,u32 key,u8 kind) {
    return object(n) && at<u32>(n)==key && at<u8>(n,0x10)==kind && object(model(n));
}
static bool textBound(u32 layer,u32 offset,u32 key) {
    const auto n=node(offset);
    return at<u32>(panel,offset)==layer && object(n) && at<u32>(n)==key &&
           object(model(n)) && at<u32>(model(n)) && object(at<u32>(n,0x14));
}
static bool rowsBound() {
    const auto first=at<u32>(panel), second=at<u32>(panel,4);
    constexpr u32 keys[]={0xd3cead81,0xa4c99d17,0x3dc0ccad,0x4ac7fc3b,0xd4a36998,0xef643221};
    if (!object(first) || !object(second) || first==second) return false;
    for (unsigned i=0;i<6;++i)
        if (!textBound(i<3?first:second,0x1c+8*i,keys[i])) return false;
    return true;
}
static void visible(unsigned off,bool on) {
    reinterpret_cast<void(*)(u32,u32)>(showGroup)(panel+off,on);
}
static void dirty(u32 layer,u32 n) {
    const auto cache=at<u32>(n,0xc);
    if (cache) at<u8>(cache,0x12)=3;
    else reinterpret_cast<void(*)(u32,u32)>(refresh)(layer,n);
}
static void text(unsigned off,const char16_t* s) {
    u32 format[96]{},length=0;
    while (s && s[length]) ++length;
    reinterpret_cast<void(*)(u32,u32,const char16_t*,u32,u32*)>(setText)(
        node(off),at<u32>(panel,off),s,length,format);
}
static void color(unsigned off,bool on) {
    const u32 c=on ? 0xfff0f0f0 : 0xff646464;
    reinterpret_cast<void(*)(u32,const u32*)>(tintText)(panel+off,&c);
}
static const char16_t* bulkLabel(unsigned lang) {
    return lang==2 ? u"全部送至道具箱" : lang==1 ? u"全てアイテムBOXへ" : nullptr;
}
struct Piece {
    u32 node, data;
    bool bind(u32 ptr,u32 key,u8 kind) {
        if (!validNode(ptr,key,kind)) return false;
        node=ptr; data=model(node);
        return true;
    }
};
struct Parts {
    u32 main,tail,clock;
    Piece background[3],timeGroup;
    bool bind() {
        main=at<u32>(panel); tail=at<u32>(panel,4); clock=at<u32>(panel,8);
        if (!rowsBound() || !object(clock) || at<u32>(main)!=0xd4419de3 ||
            at<u32>(tail)!=0x0e198b8c || at<u32>(clock)!=0xdb332c5c ||
            !(at<u32>(main,0x44)&0x400) || (at<u32>(tail,0x44)&0x400) ||
            !textBound(clock,0x4c,0x106ffff9) || !textBound(clock,0x54,0x61974b81)) return false;
        constexpr u32 groups[]={0x10e759ad,0x2da06b1f,0x3c6812e6,0xc6cf6b58,0x7a127f9b,0x86618eae,0x89ee0817};
        for (unsigned i=0;i<7;++i) {
            const unsigned off=0xe4+8*i;
            if (at<u32>(panel,off)!=(i?tail:main) || !validNode(node(off),groups[i],1)) return false;
        }
        if (!timeGroup.bind(at<u32>(clock,8),0xb1f4dc9f,1) ||
            !validNode(node(0xbc),0x5aa75b89,1) || at<u32>(panel,0xbc)!=main) return false;
        constexpr u32 keys[]={0x2fed60c6,0x10c042af,0x89c91315};
        auto child=at<u32>(node(0xbc),0x20);
        unsigned found=0;
        for (unsigned n=0;child && n<5;++n) {
            if (!object(child) || at<u32>(child,0x1c)!=node(0xbc)) return false;
            for (unsigned i=0;i<3;++i) if (at<u32>(child)==keys[i]) {
                if (!background[i].bind(child,keys[i],0) || at<float>(model(child),0x24)!=77.f) return false;
                found|=1u<<i;
            }
            child=at<u32>(child,0x14);
        }
        return found==7;
    }
};
struct Five {
    Parts parts;
    float tailY,timeY,cursorY;
    bool installed,cursorVisible;
    void restore() {
        if (!installed) return;
        installed=false;
        const auto &a=parts;
        if (at<u32>(panel)!=a.main || at<u32>(panel,4)!=a.tail || at<u32>(panel,8)!=a.clock ||
            at<u32>(a.clock,8)!=a.timeGroup.node || model(a.timeGroup.node)!=a.timeGroup.data) return;
        // The native builder hides all five groups immediately after this hook.
        // Restore only geometry still owned by this specific binding.
        if (at<float>(a.tail,0x2c)==at<float>(a.main,0x2c)-54.f) at<float>(a.tail,0x2c)=tailY;
        if (at<float>(a.timeGroup.data,4)==timeY-36.f) {
            at<float>(a.timeGroup.data,4)=timeY;
            dirty(a.clock,a.timeGroup.node);
        }
        if (validNode(node(0x114),0x89ee0817,1)) {
            at<float>(model(node(0x114)),4)=cursorY;
            visible(0x114,cursorVisible);
        }
        if (!validNode(node(0xbc),0x5aa75b89,1)) return;
        auto child=at<u32>(node(0xbc),0x20);
        for (unsigned n=0;child && n<5;++n) {
            if (!object(child) || at<u32>(child,0x1c)!=node(0xbc)) return;
            for (const auto &p:a.background) {
                if (child==p.node && model(child)==p.data && at<float>(p.data,0x24)==113.f) {
                    at<float>(p.data,0x24)=77.f;
                    dirty(a.main,child);
                }
            }
            child=at<u32>(child,0x14);
        }
    }
    void draw(unsigned lang,unsigned row,bool empty,bool selecting) {
        const auto &a=parts;
        tailY=at<float>(a.tail,0x2c);
        timeY=at<float>(a.timeGroup.data,4);
        cursorY=at<float>(model(node(0x114)),4);
        cursorVisible=(at<u32>(model(node(0x114)),0x24)&1)!=0;
        installed=true;
        for (const auto &p:a.background) {
            at<float>(p.data,0x24)=113.f;
            dirty(a.main,p.node);
        }
        // ui012_g_time owns both timer labels and the backing strip. The game
        // rewrites the outer layer Y every tick. Its child moves only once.
        at<float>(a.timeGroup.data,4)=timeY-36.f;
        dirty(a.clock,a.timeGroup.node);
        at<float>(a.tail,0x2c)=at<float>(a.main,0x2c)-54.f;
        for (unsigned i=0;i<5;++i) visible(0xec+8*i,i==3);
        text(0x44,nullptr);
        text(0x1c,bulkLabel(lang));
        constexpr u32 ids[]={0x2c,0x1b,0x1c,0x1d};
        for (unsigned i=0;i<4;++i)
            reinterpret_cast<void(*)(u32,u32,u32)>(setLabel)(panel+0x24+8*i,0,ids[i]);
        for (unsigned i=0;i<5;++i)
            color(0x1c+8*i,empty ? i==4 : selecting ? i==row : i<4);
        at<float>(model(node(0xe4)),4)=row<3 ? 120.f-18.f*row : 120.f;
        at<float>(model(node(0x114)),4)=row==4 ? 102.f : 120.f;
        visible(0xe4,row<3); visible(0x114,row>=3);
        reinterpret_cast<void(*)(u32,u32)>(showLayer)(a.tail,1);
    }
};
static Five five;
static u32 pending;
static unsigned language;
static bool emptyGrid;
extern "C" __attribute__((used,noinline))
void Q21ResetPolicy(Frame* f,unsigned) {
    f->r[4]=0; f->next=0x2e828c;
    if (f->r[7]!=panel) return;
    pending=0;
    five.restore();
}
extern "C" __attribute__((used,noinline))
void Q21StagePolicy(Frame* f,unsigned) {
    const u32 p=f->r[4];
    const auto state=at<signed char>(p,5);
    f->r[0]=state; f->next=0xab6434;
    if (!state) view={p,at<u8>(p,4),true,false,false};
    else if (view.owner!=p || view.kind!=at<u8>(p,4) || !rewardsOn.load(std::memory_order_acquire)) view={};
    else if (state!=1) view={p,at<u8>(p,4),false,false,false};
    else if (at<u8>(p,6)!=0) view.bulk=false;
}
extern "C" __attribute__((used,noinline))
void Q21RowsPolicy(Frame* f,unsigned) {
    const u32 p=f->r[5];
    f->r[0]=at<signed char>(p,6); f->next=0xa969b0;
    pending=0;
    if (p!=view.owner) return;
    view.ready=false; view.shifted=false;
    const unsigned state=at<u8>(p,5);
    if (!rewardsOn.load(std::memory_order_acquire) || view.kind!=at<u8>(p,4) ||
        view.kind<1 || view.kind>2 || state<1 || state>4 || f->r[0]>2) return;
    const unsigned lang=StartMenuLocale();
    if (!bulkLabel(lang) || five.installed || !five.parts.bind()) {
        view={}; return;
    }
    emptyGrid=reinterpret_cast<unsigned(*)(u32,unsigned)>(isEmpty)(p,view.kind-1)!=0;
    if (f->r[0] || state!=1 || emptyGrid) view.bulk=false;
    // Keep the logical index native for item selection, sale and Finish help.
    if (emptyGrid) f->r[0]=2;
    else if (view.bulk) f->r[0]=1;
    pending=p;
    language=lang;
}
extern "C" __attribute__((used,noinline))
void Q21PaintPolicy(Frame* f,unsigned) {
    f->next=0xa97b9c;
    const u32 p=pending;
    pending=0;
    if (!p || p!=view.owner || !rewardsOn.load(std::memory_order_acquire)) return;
    const unsigned state=at<u8>(p,5);
    if (state<1 || state>4 || at<u8>(p,4)!=view.kind || at<u8>(p,6)>2) return;
    const unsigned row=emptyGrid ? 4 : view.bulk ? 0 : 1+at<u8>(p,6);
    five.draw(language,row,emptyGrid,state!=1);
    view.shifted=true;
    view.ready=state==1 && !emptyGrid;
}
FRAME_REPLAY(Q21ResetReplay,0,Q21ResetPolicy)
FRAME_REPLAY(Q21PaintReplay,0,Q21PaintPolicy)
extern "C" __attribute__((used,noinline))
void Q21MovePolicy(Frame* f,unsigned) {
    f->lr=0xab6504; f->next=0xb69da4;
    const auto p=f->r[4];
    if (!active(p) || !view.ready || f->r[0]!=p+6 || at<u8>(p,6)>2) return;
    u8 index=view.bulk ? 0 : at<u8>(p,6)+1;
    const u32 moved=reinterpret_cast<u32(*)(u8*,u32,u32)>(0xb69da4)(&index,4,1);
    if (moved && index<4) {
        view.bulk=index==0;
        at<u8>(p,6)=index ? index-1 : 0;
        view.ready=false;
    }
    f->r[0]=moved; f->next=f->lr;
}
FRAME_REPLAY(Q21StageReplay,0,Q21StagePolicy)
FRAME_REPLAY(Q21RowsReplay,0,Q21RowsPolicy)
FRAME_REPLAY(Q21MoveReplay,0,Q21MovePolicy)

static bool send(u32 p,u32 save,u32 slot) {
    const unsigned id=at<u16>(slot);
    const int count=at<short>(slot,2);
    if (!id || id>=0x790 || count<=0) return false;
    const u32 cap=reinterpret_cast<u32(*)(u32,u32)>(0xc02ce8)(save,save+0x58);
    const u32 room=reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0xc0570c)(save,id,save+0x1b6,cap);
    if (at<u8>(0xee2c04,id*20+2)&0x10) {
        // Native appraisal staging runs before the ordinary capacity result.
        // The u16 queue extends from +dc1c to its own cursor at +dd48.
        const u32 quest=at<u32>(0xf9fb1c);
        if (!quest || count>150 || at<u16>(quest,0xdd48)+count>150) return false;
        reinterpret_cast<void(*)(u32,u32)>(0xaa8b40)(p,slot);
        return !at<u16>(slot);
    }
    if (!room) return false;
    reinterpret_cast<void(*)(u32,u32)>(0xaa1ae0)(p,id);
    u32 index=0;
    const u32 left=reinterpret_cast<u32(*)(u32,u32,int,u32*)>(0xc03d28)(save,id,count,&index);
    if (left>=unsigned(count)) return false;
    if (!left) at<u16>(slot)=0;
    at<u16>(slot,2)=left;
    return true;
}
extern "C" __attribute__((used,noinline))
void Q21AcceptPolicy(Frame* f,unsigned) {
    const u32 p=f->r[4];
    f->r[0]=at<u8>(p,6); f->next=0xab6550;
    if (!active(p) || !view.bulk || f->r[0]) return;
    // Native A, nonempty and top-level checks have already succeeded.
    f->next=0xab7c84;
    if (!view.ready || !view.shifted || f->r[7]!=view.kind-1u || !rowsBound()) return;
    view.ready=false;
    const u32 save=at<u32>(0xfb02a8), state=at<u32>(0xf98f08);
    if (!save || !state || !reinterpret_cast<u32(*)(u32)>(0xae08bc)(state)) return;
    const u32 first=p+(view.kind==1 ? 0x4a : 0x10a);
    bool any=false;
    for (unsigned i=0;i<48;++i) any |= send(p,save,first+4*i);
    reinterpret_cast<void(*)(u32,u32)>(0x30d544)(at<u32>(0xfad88c),any ? 0x1f : 3);
    if (reinterpret_cast<unsigned(*)(u32,unsigned)>(0xa9da28)(p,view.kind-1)) {
        view.bulk=false; f->next=0xab75f4;
    }
}
FRAME_REPLAY(Q21AcceptReplay,0,Q21AcceptPolicy)

struct Route { u32 site,word; void (*entry)(); };
static constexpr Route routes[]={
    {0xb7e5f4,0xe1b06000,Q20PanelReplay},{0xb771ac,0xe3a0c000,Q20TargetReplay},
    {0xab6430,0xe1d400d5,Q21StageReplay},{0xa969ac,0xe1d500d6,Q21RowsReplay},
    {0x2e8288,0xe3a04000,Q21ResetReplay},{0xa97b98,0xe320f000,Q21PaintReplay},
    {0xab6500,0xeb02ce27,Q21MoveReplay},
    {0xab654c,0xe5d40006,Q21AcceptReplay},
};
static Hook hooks[sizeof(routes)/sizeof(*routes)];
static bool attach(bool target) {
    static constexpr u32 checks[][2]={
        {0xbe9ac4,0xe92d41f0},{0x936e58,0xe5901e28},{0x8ff988,0xe92d4070},
        {0x13f388,hud},{0xb77088,0x0a000047},
        {0xacdd50,0xe92d47f0},{0x595330,0xe3510002},{0x2e8930,0xe59f104c},
        {0xae08bc,0xe92d4070},{0xc02ce8,0xe2811a0f},{0xc0570c,0xe92d47f0},
        {0xc03d28,0xe92d40f0},{0xaa1ae0,0xe59f3070},{0xaa8b40,0xe59f008c},
        {0xa9da28,0xe3510000},{0xb69da4,0xe1a0c000},{0x30d544,0xe5902088},
        {0xab75f4,0xe3a01001},{0xab7c84,0xe3a00001},
        {0xace240,0xe92d0070},{0xd757e4,0xe5903004},{0xacfa2c,0xe52d4004},{0xac9d84,0xe5902004},
    };
    for (unsigned i=target?0:5;i<(target?5:sizeof(checks)/sizeof(*checks));++i)
        if (!SharedAdapter::NativeWord(checks[i][0],checks[i][1])) return false;
    const unsigned first=target?0:2, end=target?2:sizeof(routes)/sizeof(*routes);
    for (unsigned i=first;i<end;++i)
        if (!hooks[i].IsEnabled() && !SharedAdapter::NativeWord(routes[i].site,routes[i].word)) return false;
    for (unsigned i=first;i<end;++i)
        if (!SharedAdapter::AttachReplay(hooks[i],routes[i].site,routes[i].word,
                                        reinterpret_cast<u32>(routes[i].entry))) return false;
    return true;
}
template<bool target> static void toggle(MenuEntry* entry) {
    auto& enabled=target ? targetOn : rewardsOn;
    const bool on=!enabled.load(std::memory_order_acquire);
    const char* name=target ? "R3 Target Cycle" : "Send All to Item Box";
    if (on && !attach(target)) {
        entry->Name()=std::string(name)+" [OFF] (hook refused)";
        return;
    }
    enabled.store(on,std::memory_order_release);
    entry->Name()=std::string(name)+(on ? " [ON]" : " [OFF]");
    FeatureSettings::Changed(entry,on);
}
static void Append(MenuFolder& menu,bool ready) {
    auto* a=new MenuEntry("R3 Target Cycle [OFF]",nullptr,toggle<true>,"Map an Azahar controller button to Debug.");
    auto* b=new MenuEntry("Send All to Item Box [OFF]",nullptr,toggle<false>,"Send all rewards on this page to the Item Box.");
    FeatureSettings::Track(FeatureSettings::Id::TargetCycle,a,ready);
    FeatureSettings::Track(FeatureSettings::Id::AllRewards,b,ready);
    menu.Append(a); menu.Append(b);
}
}}
