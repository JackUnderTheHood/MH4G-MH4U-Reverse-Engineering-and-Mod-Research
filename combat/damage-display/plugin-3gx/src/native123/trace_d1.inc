// Compile the normal, unarmed P7 path. The mesh checks below are taken
// directly from the pinned P7 source, including the second pre-submit check.
namespace D1 {
constexpr u32 run=0;
u32 poseId{};
struct Producer {
    static constexpr bool on=false;
    static constexpr u32 id=0;
    Producer(u32,u32,u64) {}
};
struct Pass {
    static constexpr u32 id=0,stamp=0;
    u32 stage=1,slot=6,seen=0;
};
struct NoCounter { void fetch_add(u32) const {} };
constexpr NoCounter scans{};
inline void Quiet() {}
inline u32 Bits(float) { return 0; }
template<typename... Args> inline void Log(Args...) {}
inline void Schedule(const Pass&,u32,u32,u32,u32) {}
u32 Check(const Mesh& m,u32& actual) {
    if (!m.wrapper) return 1;
    if ((actual=Word(0x01037bf0))!=m.pool) return 2;
    if ((actual=Word(0x0109cd44))!=m.heap) return 3;
    if ((actual=Word(0x010380e8))!=m.map) return 4;
    if ((actual=Word(0x010380ec))!=m.length) return 5;
    if ((actual=Word(0x010621b8))!=m.delta) return 6;
    if (!R(m.wrapper,44)) return 7;
    if ((actual=Word(m.wrapper))!=0xe5a6dc) return 8;
    if ((actual=Word(m.wrapper+4))!=0xffffffff) return 9;
    if ((actual=Word(m.wrapper+8))!=1) return 10;
    if ((actual=Word(m.wrapper+16))&0xff00) return 11;
    if ((actual=Word(m.wrapper+20))!=MeshBytes) return 12;
    if ((actual=Word(m.wrapper+24))!=m.data) return 13;
    return 0;
}
bool Eligible(Pass& pass,const Mesh& m,u32 slot,u32 phase) {
    u32 value=0;
    const u32 reason=Check(m,value);
    if (pass.id) {
        pass.seen|=1u<<slot;
        if (slot==5 || reason) Log(6,pass.id,pass.stamp,slot,phase,reason,value,m.wrapper,m.physical);
    }
    return !reason;
}
}
