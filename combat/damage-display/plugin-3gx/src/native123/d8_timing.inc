// Guest is usable on unmodified Azahar. Only the matching optional host
// observes this leaf at runtime. Its two argument registers are the whole ABI.
extern "C" __attribute__((naked,noinline,noclone,used)) void D8Pulse(u32,u32) {
    asm volatile("mov r12,r12\n bx lr\n .word 0x41445254\n .word 0xA700010A");
}
std::atomic<u32> hits{0};
u32 armEpoch{},lifeAtArm{};
extern "C" void D8Hit(u32 capture,u32 amount,u32 part,u32 source,u32 obj,u32 vt,u32 identity) {
    Scope guard;
    if (!guard.on || enabled.load()!=capture) return;
    const u32 ordinal=hits.fetch_add(1)+1;
    D8Pulse(4,ordinal);
    const u64 now=svcGetSystemTick();
    Log(19,capture,0,u32(now),u32(now>>32),ordinal,amount,part,source,obj,vt,identity);
}
