// One bounded step per qualified, empty, pre-contact upper HUD frame.
// Called with the existing writer and mailbox locks. No GX publication,
// pending pose, vertex write, native hit, observer or simulated completion.
constexpr unsigned StockSteps=14;
unsigned stockStep{},stockMask{};
#include "prime_pulse.inc"
static bool ExerciseRoom(unsigned phase) {
    static u32 nodes[2][17]{}, records[2][14]{}, registry[32]{};
    const u32 handles[]{32,33};
    const u32 bank[21]={0x31001000,256,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1};
    for(unsigned i=0;i<2;++i) {
        u32 *n=nodes[i], *p=records[i];
        registry[i]=reinterpret_cast<u32>(n);
        n[0]=handles[i]; n[6]=reinterpret_cast<u32>(p); n[7]=48; n[8]=2; n[11]=0x300;
        p[0]=1; p[1]=0x31002000+i*0x1000; p[2]=256;
        p[7]=3; p[8]=0x1f001000; p[9]=0x1f002000;
    }
    if (phase>=8) {
        // Only these private nodes and their records are dereferenced. The
        // linear list address is an arithmetic interval, never read or issued.
        const u32 busy=0, cursor=records[0][1]+1024;
        nodes[0][8]=1; records[0][2]=1024;
        nodes[1][1]=records[1][1]; nodes[1][2]=0x1000;
        nodes[1][9]=nodes[1][10]=2; records[1][11]=0x019000f0;
        PeerWindow view{1,registry[0],registry[phase==8],0,0};
        BuilderHeader hdr{};
        if (!view.Header(reinterpret_cast<u32>(&busy),reinterpret_cast<u32>(handles),
                         reinterpret_cast<u32>(&cursor),hdr) ||
            hdr.list+hdr.size!=hdr.cursor || hdr.ordinal!=1) return false;
        return view.CheckPeer(reinterpret_cast<u32>(&busy),reinterpret_cast<u32>(handles));
    }
    return CheckRoom(reinterpret_cast<u32>(handles),reinterpret_cast<u32>(registry),
                     reinterpret_cast<u32>(bank),registry[0],0x31004000,0x31005000);
}
static bool ExerciseTail() {
    // The alternative terminal has an omitted four-word block and no pad.
    static constexpr u32 pre[]={
        0,0xf0208,0,0xf020b,0,0xf020e,0,0xf0211,0,0xf0214,0,0xf0217,0,0xf021a,0,0xf021d,0,0xf0220,0,0xf0223,0,0xf0226,0,0xf0111,1,0xf011d,0x011ff100,0xf011e,
        0x45e000,0xf0041,0x469000,0xf0043,3,0xf0065,0,0xf0066,
        0x018f00ef,0xf0067,0,0xf0068,1,0x805f0200,15,0,0,0,0x10100000,0,0,0xf0111};
    static constexpr u32 end[]={1,0xf0111,1,0xf0111,1,0xf0110,0x12345678,0xf0010};
    constexpr unsigned n=sizeof(pre)/4;
    constexpr unsigned words=n+230+8;
    static_assert(words<=BodyWords && !(words%4),"private terminal size");
    std::memcpy(commands,pre,sizeof(pre));
    std::memcpy(commands+n,KnownTail,168*4);
    std::memcpy(commands+n+168,KnownTail+172,62*4);
    std::memcpy(commands+n+230,end,sizeof(end));
    Tail t{};
    const u32 list=reinterpret_cast<u32>(commands);
    const u32 record[]={1,list,words*4,0,0,0,0};
    const u32 table=reinterpret_cast<u32>(record);
    const BuilderHeader h{table,1,2,table,list,words*4,list+words*4};
    PeerWindow view{1,0,0,0,0};
    Replay replay{};
    return unified_scan_inputs(commands,commands+n,0)==0x7ff &&
           ResolveUpper(view,h,8,t,replay,nullptr) && t.shader==commands+n;
}
__attribute__((noinline,noclone)) bool StockPrime(unsigned step,u32 sp,u32 renderer) {
    if (step<3) return StockDigits::SampleSource(step)!=0;
    --step; // Preserve P6 camera and planning order.
    if (step==2) {
        // The checked viewport and matrix copy are read-only. Do not run
        // native shake selection from a rehearsal or touch live trace counts.
        ImpactCamera snapshot{};
        CameraInputs data{};
        ImpactTrace local{};
        return CopyCamera(sp,renderer,snapshot,data,local)==ImpactView::Ready;
    }
    if (step==3 || step==8 || step==9) return ExerciseRoom(step);
    if (step==4) return ExerciseTail();
    static IndependentOverlay::Layer preview;
    static DigitWire::Frame labels{DigitWire::Magic,DigitWire::Version,0,0,0,DigitWire::Normal,{}};
    using S=SharedAdapter::DamageStyle;
    if (step>=10) return ExercisePulse(step,preview,labels);
    if (step==5) {
        preview.Clear();
        for (unsigned i=0;i<6;++i) {
            SharedAdapter::DamageEvent e{};
            e.amount=i==0?144:i==1?68:i==2?204:8;
            e.hitzone=i<3?51:28;
            e.style=i==0 || i==2 ? S::FixedGold : i==4 ? S::Poison : S::Hitzone;
            e.point={i==0?98.f:i==1?-98.f:i==2?102.f:float(i)*6.f,3.f,-100.f,1};
            if (!preview.Admit(e,0)) return false;
        }
    }
    ImpactCamera c{};
    c.view[0]=c.view[5]=c.view[10]=c.view[15]=1.f;
    c.projection[0]=c.projection[5]=1.f; c.projection[11]=-1.f;
    c.view[12]=step==6?-6.f:step==7?6.f:0.f;
    labels.count=0;
    RenderNumbers(preview,labels,c,ImpactView::Ready,0,0,step==5?0:step==6?160:960,step,1.f,0);
    if (step<7) return labels.count>0;
    preview.Clear();
    // Exercise the non-recording path, including a possible split.
    const unsigned count=Layout(labels,nullptr);
    static DamageDisplay::DetachedArena dry[MaxBatches];
    static u8 groups[MaxBatches];
    unsigned chunks=0; u32 used=0;
    if (!count || !ReserveBatches(count,0x31000000,0x40000,used,0x31040000,dry,groups,chunks)) return false;
    Mesh mesh{}; mesh.physical=0x25401000;
    return BuildCommands({KnownTail,1,0},mesh,glyphs,groups[0])==dry[0].bodyBytes;
}
