// Included inside the v5 producer's private namespace. Only the transfer worker
// builds commands; the gameplay thread only updates the latest pose.
extern "C" const u8 NativeDigitAtlas[], NativeDigitMesh[];
extern "C" void unified_upper_entry();
extern "C" u32 unified_scan_inputs(const u32* begin,const u32* end,u32 disabled);
extern "C" u32 hud_alloc_managed_shell(u32,u32);
extern "C" u32 svcConvertVAToPA(const void*,bool);
constexpr u32 MeshBytes = 101*4*16, DigitTextureBytes=1024*1024/2, TextureBytes=DigitTextureBytes+64*64*4;
constexpr u32 Context = 0x010ec750, Cursor = 0x01038e18;
constexpr unsigned Order[]{2,3,4,0,1,5};
struct Mesh { u32 wrapper, data, physical, pool, heap, map, length, delta; };
Mesh meshes[6]{};
unsigned warmed{}, nextMesh{}, primeMask{};
u32 atlasPhysical{};
Hook upperHook;
u32 upperInstalledWord{};
std::atomic_flag mailbox = ATOMIC_FLAG_INIT;
extern "C" { std::atomic<u32> NativePosePending{0}; }
DigitWire::Frame pose;
u32 poseDriver{}, poseStamp{};
bool publicationFault{};
alignas(8) u32 commands[1016];
DigitHost::Glyph glyphs[DigitHost::MaxGlyphInstances];
constexpr u32 KnownTail[] = {
#include "tail.inc"
};
bool Linear(u32 a,u32 n) { return n && a>=0x30000000 && a<=0x38000000-n && !(a&3); }
bool R(u32 a,u32 n) { return a && !(a&3) && Mapped(a,n,MEMPERM_READ); }
bool UpperCurrent() {
    return upperHook.IsEnabled() && (upperInstalledWord>>24)==0xea &&
        SharedAdapter::NativeWord(0xbe11d0,upperInstalledWord) &&
        SharedAdapter::NativeWord(0xbe11d4,0xe320f000);
}
bool AttachUpper() {
    constexpr u32 site=0xbe11d0;
    if (upperHook.IsEnabled()) return UpperCurrent();
    for (auto h: SharedAdapter::inventory) if (h.site==site) return false;
    constexpr struct {u32 address,bytes,hash;} guards[]={
#include "native_guards.inc"
    };
    for (auto g:guards) {
        if (!Mapped(g.address,g.bytes,MEMPERM_READ|MEMPERM_EXECUTE)) return false;
        u32 hash=2166136261;
        auto p=reinterpret_cast<const volatile u8*>(g.address);
        for (unsigned i=0;i<g.bytes;++i) hash=(hash^p[i])*16777619;
        if (hash!=g.hash) return false;
    }
    const u32 va=reinterpret_cast<u32>(NativeDigitAtlas);
    const u32 p=svcConvertVAToPA(NativeDigitAtlas,false);
    if (!p || (p&4095) || p<0x20000000 || p>0x30000000-TextureBytes) return false;
    for (u32 i=0;i<TextureBytes;i+=4096)
        if (svcConvertVAToPA(NativeDigitAtlas+i,false)!=p+i) return false;
    if (R_FAILED(svcFlushProcessDataCache(Process::GetHandle(),va,TextureBytes))) return false;
    atlasPhysical=p;
    if (!SharedAdapter::NativeWord(site+4,0xe320f000) ||
        !SharedAdapter::AttachReplay(upperHook,site,0xeb060361,reinterpret_cast<u32>(unified_upper_entry))) return false;
    if (Process::Read32(site,upperInstalledWord) && UpperCurrent()) return true;
    upperHook.Disable();
    return false;
}
namespace D1 {
__attribute__((noinline,noclone)) u32 Check(const Mesh&,u32&);
}
bool Owner(const Mesh& m) {
    u32 actual=0;
    return D1::Check(m,actual)==0;
}
void PrimeCpu(unsigned phase,const Mesh& m);
void WarmOne(u32 renderer,bool quiet) {
    if (mailbox.test_and_set(std::memory_order_acquire)) return;
    struct Unlock { ~Unlock(){mailbox.clear(std::memory_order_release);} } unlock;
    const u32 pool=Word(0x01037bf0),heap=Word(0x0109cd44);
    if (Word(0x01037c38)!=renderer-0xa0 || s32(Word(0x01037bfc))<0 || !R(pool,24) ||
        Word(pool)!=0xe5a584 || Word(pool+4)!=heap || !R(heap,0x58) || Word(heap)!=0xe42198) return;
    const u32 map=Word(0x010380e8), len=Word(0x010380ec), delta=Word(0x010621b8);
    if (len<MeshBytes || !map || map>UINT32_MAX-len) return;
    const unsigned slot=Order[warmed++];
    const u32 shell=hud_alloc_managed_shell(44,16);
    if (!shell) return;
    const u32 wrapper=reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0x617650)(shell,MeshBytes,0,0);
    if (wrapper!=shell || !R(shell,44)) return;
    const u32 data=Word(shell+24),physical=data+delta;
    Mesh m{shell,data,physical,pool,heap,map,len,delta};
    if (data<map || data-map>len-MeshBytes || (data&15) || physical<0x20000000 ||
        physical>0x28000000-MeshBytes || !Mapped(data,MeshBytes,MEMPERM_READWRITE) || !Owner(m)) return;
    for (u32 i=0;i<MeshBytes;i+=4096-(data+i)%4096)
        if (svcConvertVAToPA(reinterpret_cast<void*>(data+i),false)!=physical+i) return;
    if (svcConvertVAToPA(reinterpret_cast<void*>(data+MeshBytes-1),false)!=physical+MeshBytes-1) return;
    for (auto& old:meshes) if (old.data && data<old.data+MeshBytes && old.data<data+MeshBytes) return;
    std::memcpy(reinterpret_cast<void*>(data),NativeDigitMesh,MeshBytes);
    if (R_SUCCEEDED(svcFlushProcessDataCache(Process::GetHandle(),data,MeshBytes))) {
        meshes[slot]=m;
        if (quiet && !NativePosePending.load(std::memory_order_acquire)) PrimeCpu(warmed,m);
    }
    // Each shell owns its initial native reference until process exit. No
    // payload is rewritten, retired, or released when an animation ends.
}
__attribute__((noinline,noclone)) bool PlainRecord(u32 rec,u32 start,u32 size,u32 flag) {
    return Word(rec)==1 && Word(rec+4)==start && Word(rec+8)==size && Word(rec+12)==flag &&
           !(Word(rec+16)|Word(rec+20)|Word(rec+24));
}
#include "trace_d1.inc"
#include "window_d2.inc"
void QueueFrame(const DigitWire::Frame& f,u32 renderer,u32 stamp,u32 ticket) {
    if (mailbox.test_and_set(std::memory_order_acquire)) return;
    std::memcpy(&pose,&f,DigitWire::Bytes(f.count));
    if (ticket && NativePosePending.load()) D1::Log(12,ticket,stamp,D1::poseId);
    D1::poseId=ticket;
    poseDriver=renderer-0xa0;
    poseStamp=stamp;
    NativePosePending.store(f.count!=0,std::memory_order_release);
    mailbox.clear(std::memory_order_release);
}
struct Tail { const u32* shader; u32 vertex, offset; };
// A later loader can override attribute zero. A disabled loader's other
// fields need not be read or changed. Require all eleven component counts.
inline u32 LastParameter(const u32* p,u32 reg,u32 last,u32 id) {
    const unsigned extra=(p[1]>>20)&255;
    const unsigned index=last==reg?extra:id-reg;
    return p[index?index+1:0];
}
inline void ObserveLoaders(const u32* p,u32 reg,u32 last,u32 mask,u32& clear) {
    if (!(mask&8) || last<0x208 || reg>0x226) return;
    const unsigned first=reg<=0x208?0:(reg-0x208+2)/3;
    for (unsigned i=first;i<11;++i) {
        const unsigned id=0x208+3*i;
        if (id>last) break;
        const unsigned bit=1u<<i;
        if (LastParameter(p,reg,last,id)>>28) clear&=~bit; else clear|=bit;
    }
}
// An exact saved suffix in this unsent node will run a second time before
// the upper resolve. For the final loader counts only the last write to
// each high byte can matter. Defer the suffix to its last occurrence.
// This never removes a GX command or certifies vertex lifetime.
struct Replay {
    u32 parent, start, size, suffix;
    bool Stable() const {
        return !parent || (PlainRecord(parent,start,size,0) &&
               PlainRecord(parent+56,start+size-suffix,suffix,2));
    }
};
__attribute__((optimize("O2"))) bool EarlierInputs(u32 table,u32 ordinal,u32 bytes,u32& clear,Replay& replay) {
    for (u32 i=0;i+1<ordinal;++i) {
        const u32 rec=table+28*i,kind=Word(rec);
        if (replay.parent && rec==replay.parent+56 && !replay.Stable()) return false;
        if (kind==3) continue;
        const u32 address=Word(rec+4),size=Word(rec+8);
        if (kind!=1 || !size || (size&7) || size>512*1024 || !Linear(address,size)) return false;
        u32 scan=size;
        if (!replay.parent && i+3<ordinal) {
            const u32 suffix=Word(rec+56+8);
            Replay candidate{rec,address,size,suffix};
            if (suffix && !(suffix&7) && suffix<=size && candidate.Stable()) {
                replay=candidate;
                scan-=suffix;
            }
        }
        if (!scan) continue;
        if (scan>512*1024-bytes || !R(address,scan)) return false;
        bytes+=scan;
        auto p=reinterpret_cast<const u32*>(address);
        const auto end=p+scan/4; // a packet straddling the split fails the bounds check
        clear=unified_scan_inputs(p,end,clear);
        if (clear==UINT32_MAX) return false;
    }
    return true;
}
extern "C" { extern const unsigned char D4ScalarClass[768]={0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,2,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}; }
extern "C" { extern const unsigned char D6Span[768]={65,64,63,62,61,60,59,58,57,56,55,54,53,52,51,50,49,48,47,46,45,44,43,42,41,40,39,38,37,36,35,34,33,32,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0,1,0,33,32,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0,0,0,0,180,179,178,177,176,175,174,173,172,171,170,169,168,167,166,165,164,163,162,161,160,159,158,157,156,155,154,153,152,151,150,149,148,147,146,145,144,143,142,141,140,139,138,137,136,135,134,133,132,131,130,129,128,127,126,125,124,123,122,121,120,119,118,117,116,115,114,113,112,111,110,109,108,107,106,105,104,103,102,101,100,99,98,97,96,95,94,93,92,91,90,89,88,87,86,85,84,83,82,81,80,79,78,77,76,75,74,73,72,71,70,69,68,67,66,65,64,63,62,61,60,59,58,57,56,55,54,53,52,51,50,49,48,47,46,45,44,43,42,41,40,39,38,37,36,35,34,33,32,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0,0,225,224,223,222,221,220,219,218,217,216,215,214,213,212,211,210,209,208,207,206,205,204,203,202,201,200,199,198,197,196,195,194,193,192,191,190,189,188,187,186,185,184,183,182,181,180,179,178,177,176,175,174,173,172,171,170,169,168,167,166,165,164,163,162,161,160,159,158,157,156,155,154,153,152,151,150,149,148,147,146,145,144,143,142,141,140,139,138,137,136,135,134,133,132,131,130,129,128,127,126,125,124,123,122,121,120,119,118,117,116,115,114,113,112,111,110,109,108,107,106,105,104,103,102,101,100,99,98,97,96,95,94,93,92,91,90,89,88,87,86,85,84,83,82,81,80,79,78,77,76,75,74,73,72,71,70,69,68,67,66,65,64,63,62,61,60,59,58,57,56,55,54,53,52,51,50,49,48,47,46,45,44,43,42,41,40,39,38,37,36,35,34,33,32,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0,0,0,0,0,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,2,1,0,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0,0,6,5,4,3,2,1,0,187,186,185,184,183,182,181,180,179,178,177,176,175,174,173,172,171,170,169,168,167,166,165,164,163,162,161,160,159,158,157,156,155,154,153,152,151,150,149,148,147,146,145,144,143,142,141,140,139,138,137,136,135,134,133,132,131,130,129,128,127,126,125,124,123,122,121,120,119,118,117,116,115,114,113,112,111,110,109,108,107,106,105,104,103,102,101,100,99,98,97,96,95,94,93,92,91,90,89,88,87,86,85,84,83,82,81,80,79,78,77,76,75,74,73,72,71,70,69,68,67,66,65,64,63,62,61,60,59,58,57,56,55,54,53,52,51,50,49,48,47,46,45,44,43,42,41,40,39,38,37,36,35,34,33,32,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1};
const u32* unified_skip_plain(const u32*,const u32*); }
#include "resolve_d3.inc"
#include "d5_batch.inc"
struct Writer {
    u32* p;
    void reg(u32 r,u32 v,u32 mask=15) { *p++=v; *p++=(mask<<16)|r; }
    void group(u32 r,const u32* v,unsigned n) {
        *p++=*v++; *p++=0xf0000|r|((n-1)<<20);
        for (unsigned i=1;i<n;++i) *p++=*v++;
        if (!(n&1)) *p++=0;
    }
    void shader(const u32* code,const u32* ops) {
        reg(0x2cb,0); group(0x2cc,code,7); reg(0x2bf,1);
        reg(0x2d5,0); group(0x2d6,ops,5);
    }
};
__attribute__((noinline,noclone)) unsigned BuildCommands(const Tail& state,const Mesh& mesh,const DigitHost::Glyph* g,unsigned count) {
    // c5.xy is scale, c5.zw is translation. z/w retain the captured resolve's c95.
    static constexpr u32 code[]={0x22025000,0x00025803,0x4c07f001,0x4c07f002,
                                 0x4c200004,0x4c400004,0x88000000};
    static constexpr u32 ops[]={0x1bu<<14|0x1bu<<5|12,0x80001fe2,0x80001541,
                                0x1bu<<14|0xbbu<<5|12,0xbbu<<5|12};
    const u32* t=state.shader;
    Writer w{commands};
    w.shader(code,ops);
    w.reg(0x200,mesh.physical>>3); w.reg(0x82,0x04000400); w.reg(0x83,6);
    w.reg(0x85,atlasPhysical>>3); w.reg(0x8e,11);
    w.reg(0xc0,0x00e3000e); w.reg(0xc2,0x10000); w.reg(0x101,0x71760000);
    u32 previous=0;
    for (unsigned j=0;j<count;++j) {
        const auto& a=g[j];
        const unsigned flags=a.digit;
        const bool halo=flags&DigitHost::HaloBit,fill=flags&DigitHost::FillBit;
        const unsigned tile=halo?100:2*(10*((flags>>5)&7)+(flags&15))+fill;
        const u32 color=Paint(a);
        if (halo) {
            // A8 masks use the exact constant RGB and texture alpha path of digit ink.
            const u32 maskOffset=(flags&DigitHost::NegativeHaloBit)?4096u:0u;
            w.reg(0x82,0x00400040); w.reg(0x85,(atlasPhysical+DigitTextureBytes+maskOffset)>>3); w.reg(0x8e,8);
            w.reg(0xc0,0x00e3000e); w.reg(0xc1,0); w.reg(0xc2,0x10000);
        }
        if (!ShareC5(g,j)) {
            const float uniform[4]={-a.x,-a.y,-a.xx,-a.yy}; // PICA float mode takes W,Z,Y,X.
            // Set c5 and its WZYX values as one sequential packet. All four
            // data ports feed the same vertex uniform FIFO.
            *w.p++=0x80000005; *w.p++=0x804f02c0;
            std::memcpy(w.p,uniform,16); w.p+=4;
        }
        if (!j || previous!=color) w.reg(0xc3,color);
        previous=color;
        w.reg(0x25f,1); w.reg(0x253,1,1); w.reg(0x22a,4*tile);
        w.reg(0x245,0); w.reg(0x22e,1); w.reg(0x245,1); w.reg(0x231,1);
        if (halo) {
            w.reg(0x82,0x04000400); w.reg(0x85,atlasPhysical>>3); w.reg(0x8e,11);
            w.reg(0xc0,0x00e3000e); w.reg(0xc1,0); w.reg(0xc2,0x10000);
        }
    }
    // Replay only the stock register state we touched; never repeat its draw.
    u32 stockCode[]={t[4],t[6],t[7],t[8],t[9],t[10],t[11]};
    u32 stockOps[]={t[16],t[18],t[19],t[20],t[21]};
    w.shader(stockCode,stockOps);
    u32 stockC5[]={t[88],t[90],t[91],t[92]};
    w.reg(0x2c0,0x80000005); w.group(0x2c1,stockC5,4);
    w.reg(0x200,state.vertex); w.reg(0x82,t[100]); w.reg(0x83,t[102]); w.reg(0x85,t[106]);
    w.reg(0x8e,0); w.reg(0xc0,0x0ee00ee3); w.reg(0xc2,0); w.reg(0xc3,0);
    w.reg(0x101,0x01110000); w.reg(0x22a,state.offset); w.reg(0x253,0,3);
    return (w.p-commands)*4;
}

__attribute__((noinline,noclone)) unsigned Layout(const DigitWire::Frame& frame,unsigned* ranges=nullptr) {
    DigitHost::View view{};
    view.w=view.targetWidth=2000; view.h=view.targetHeight=1200; view.landscape=true; view.renderScale=5;
    return DigitHost::LayoutGlyphs(frame,view,glyphs,ranges);
}

// Pure arithmetic. Both callers use their own output arrays. No dereference of base.
__attribute__((noinline,noclone)) bool ReserveBatches(unsigned count,u32 base,u32 length,u32& used,
        u32 limit,DamageDisplay::DetachedArena* plan,u8* batch,unsigned& chunks) {
    for (unsigned i=0;i<count;) {
        if (chunks>=MaxBatches) return false;
        const unsigned j=chunks++;
        const unsigned bytes=PlanBatch(glyphs+i,count-i,batch[j]);
        if (!batch[j]) return false;
        i+=batch[j];
        if (!DamageDisplay::DetachedArena::Reserve(base,length,used,used,base+used,limit,bytes,plan[j])) return false;
        used+=plan[j].sealedBytes;
    }
    return chunks!=0;
}
#include "d5_prime.inc"

__attribute__((noinline,noclone)) bool CheckRoom(u32 handles,u32 registry,u32 bank,u32 selected,u32 start,u32 end) {
    auto disjoint=[=](u32 a,u32 n){return n && a && n<=UINT32_MAX-a && (a>=end || a+n<=start);};
    u32 nodes[2]{};
    for (unsigned k=0;k<2;++k) {
        const u32 handle=Word(handles+4*k);
        if (!handle) return false;
        u32 node=Word(registry+4*(handle&31));
        for (unsigned i=0;;++i) {
            if (i==16 || !R(node,0x44)) return false;
            if (Word(node)==handle) break;
            node=Word(node+0x40);
        }
        nodes[k]=node;
        const u32 table=Word(node+24),built=Word(node+32),sent=Word(node+36),ack=Word(node+40);
        if (Word(node+44)!=0x300 || built>48 || built>Word(node+28) || sent>built || ack>sent ||
            (built && !R(table,28*built))) return false;
        for (u32 i=ack;i<built;++i) {
            const u32 rec=table+28*i,kind=Word(rec);
            if (kind==1) {
                if (!disjoint(Word(rec+4),Word(rec+8))) return false;
            } else if (kind!=3 || Word(rec+4)<0x1f000000 || Word(rec+4)>=0x1f600000 ||
                       Word(rec+8)<0x1f000000 || Word(rec+8)>=0x1f600000) return false;
        }
        if (Word(node+32)!=built || Word(node+36)!=sent || Word(node+40)!=ack) return false;
    }
    if (nodes[0]==nodes[1] || Word(nodes[0]+24)==Word(nodes[1]+24) ||
        (selected!=nodes[0] && selected!=nodes[1])) return false;
    u32 saved[21];
    const auto* live=reinterpret_cast<const u32*>(bank);
    u32* out=saved; auto ptr=live;
    asm volatile(
        ".rept 5\n"
        "ldmia %[ptr]!,{r2,r3,r4,r12}\n"
        "stmia %[out]!,{r2,r3,r4,r12}\n"
        ".endr\n"
        "ldr r2,[%[ptr]]\n"
        "str r2,[%[out]]\n"
        : [ptr] "+&r"(ptr), [out] "+&r"(out) : : "r2","r3","r4","r12","memory");
    if (saved[20]>10) return false;
    for (unsigned i=0;i<(saved[20]?saved[20]:1);++i) {
        if (!saved[20] && !saved[0] && !saved[1]) continue;
        if (!disjoint(saved[2*i],saved[2*i+1]&0x3fffffff)) return false;
    }
    asm volatile("" ::: "memory");
    return StockExact(live,saved,21)==0;
}
inline bool RoomClear(u32 driver,u32 selected,u32 start,u32 end) {
    return CheckRoom(driver+0x8a64,Context+0x1c,driver+0x7b48,selected,start,end);
}
#include "upper_plan.inc"
#include "stock_extra.inc"
// The game's copy and finalizer run at the original upper-transfer call site.
// Reserve all records before writing any, including the subsequent stock transfer.
extern "C" void unified_upper_pass(u32 src,const u32* originalStack) {
    if (!NativePosePending.load(std::memory_order_acquire) || publicationFault ||
        originalStack[1]!=240 || originalStack[2]!=400 || originalStack[0]<0x1f000000 ||
        originalStack[0]>0x1f600000-400*240*2 || src<0x1f000000+112*1024 ||
        src>0x1f600000-400*1024 || mailbox.test_and_set(std::memory_order_acquire)) return;
    struct Unlock { ~Unlock(){mailbox.clear(std::memory_order_release);} } unlock;
    D1::Pass trace;
    if (trace.id) D8Pulse(13,trace.id);
    UpperWindow window(trace);
    if (!window.Pose()) return;
    trace.stage=2;
    BuilderHeader header;
    if (!window.Header(Context+0x18,window.driver+0x8a64,Cursor,header)) return;
    const u32 node=window.selected,table=header.table,ordinal=header.ordinal,cursor=header.cursor;
    Tail tail{};
    Replay replay{};
    D1::Pass* log=trace.id?&trace:nullptr;
    if (!ResolveUpper(window,header,src-0x07000000-112*1024,tail,replay,log)) return;
    trace.stage=5;
    if (trace.id) D8Pulse(14,trace.id);
    const Mesh* chosen=nullptr;
    unsigned ordinalMesh=0;
    for (unsigned i=0;i<6;++i) {
        ordinalMesh=(nextMesh+i)%6;
        const auto& m=meshes[Order[ordinalMesh]];
        if (D1::Eligible(trace,m,Order[ordinalMesh],1)) {chosen=&m; trace.slot=Order[ordinalMesh]; break;}
    }
    if (!chosen) return;
    trace.stage=6;
    UpperPlan planned;
    if (!PlanUpper(pose,header,node,Cursor,planned,log)) return;
    const unsigned chunks=planned.chunks;
    const auto* plan=planned.lists;
    const auto* batch=planned.batch;
    trace.stage=8;
    if (!RoomClear(poseDriver,node,cursor,planned.end) || !RecordsStable(node,Cursor,header,replay) ||
        !D1::Eligible(trace,*chosen,trace.slot,2) || pose.epoch!=epoch.load() ||
        !window.Stable(cursor,planned.end,table,ordinal+chunks+1)) return;
    trace.stage=9;
    if (trace.id) D8Pulse(15,trace.id);
    unsigned first=0;
    for (unsigned j=0;j<chunks;++j) {
        const auto& a=plan[j];
        if (BuildCommands(tail,*chosen,glyphs+first,batch[j])!=a.bodyBytes) return;
        if (trace.id) D1::Log(13,trace.id,poseStamp,j,first,batch[j],a.start,a.sealedBytes);
        first+=batch[j];
        reinterpret_cast<void(*)(const u32*,u32,u32)>(0xd61e7c)(commands,a.bodyBytes,1);
        reinterpret_cast<void(*)()>(0xd63a80)();
        const u32 rec=table+28*(ordinal+j);
        if (Word(node+32)!=ordinal+j+1 || Word(Cursor)!=a.start+a.sealedBytes ||
            Word(rec)!=1 || Word(rec+4)!=a.start || Word(rec+8)!=a.sealedBytes || Word(rec+12) ||
            Word(rec+16) || Word(rec+20) || Word(rec+24) ||
            Word(Word(Cursor)-8)!=0x12345678 || Word(Word(Cursor)-4)!=0xf0010) {
            publicationFault=true;
            return;
        }
    }
    nextMesh=(ordinalMesh+1)%6;
    trace.stage=10;
    if (trace.id) D8Pulse(16,trace.id);
    D1::Schedule(trace,node,table,ordinal,chunks);
}
