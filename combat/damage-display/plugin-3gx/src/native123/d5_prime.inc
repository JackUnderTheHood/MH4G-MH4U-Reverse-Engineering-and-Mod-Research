// Private scratch only. These calls share the same linked producer, layout,
// command builder and byte planner as real draws. Never dispatch a command.
void PrimeCpu(unsigned phase,const Mesh& m) {
    static volatile u32 scratch;
    static IndependentOverlay::Layer exercise;
    static DigitWire::Frame rehearsal{DigitWire::Magic,DigitWire::Version,0,0,0,DigitWire::Normal,{}};
    if (phase==1 || phase==6) {
        ImpactCamera camera{};
        camera.view[0]=camera.view[5]=camera.view[10]=camera.view[15]=1.f;
        camera.projection[0]=camera.projection[5]=1.f;
        camera.projection[11]=-1.f;
        if (phase==1 && !camera.OrdinaryPerspective()) return;
        if (phase==1) {
            exercise.Clear();
            using S=SharedAdapter::DamageStyle;
            for (auto style:{S::PositiveCritical,S::ShellOrPhial,S::Blast,S::Hitzone,S::NegativeCritical}) {
                SharedAdapter::DamageEvent e{};
                e.amount=style==S::PositiveCritical?29:106;
                e.hitzone=50; e.style=style;
                e.point={0.f,0.f,-100.f,1};
                if (style==S::Blast) e.point={-32.52f,66.66667f,-100.f,1};
                if (!exercise.HasRoom(0) || !exercise.Admit(e,0)) return;
            }
        }
        rehearsal.count=0;
        RenderNumbers(exercise,rehearsal,camera,ImpactView::Ready,0,0,
                      phase==1?0:880,phase==1?1:2,1.f,0);
        scratch=rehearsal.count;
        if (phase==6) exercise.Clear();
    } else if (phase==2) {
        static constexpr u32 loader[]={0,0xf0208,0,0xf020b,0,0xf0111,0,0xf0111};
        static constexpr u32 descriptor[]={1,0x31000000,sizeof(loader),2,0,0,0};
        if (!PlainRecord(reinterpret_cast<u32>(descriptor),0x31000000,sizeof(loader),2)) return;
        const u32 clear=unified_scan_inputs(loader,loader+8,0);
        scratch=unified_scan_inputs(KnownTail,KnownTail+sizeof(KnownTail)/4,clear);
    } else if (phase==3) {
        static constexpr u32 prefix[]={
            1,0xf011d,0x011ff100,0xf011e,0x45e000,0xf0041,0x469000,0xf0043,
            0,0xf0065,0,0xf0066,0x018f00ef,0xf0067,0,0xf0068,1,0x805f0200,15,0,0,0,0x10100000,0};
        static constexpr u32 end[]={1,0xf0111,0,0x8025e,1,0xf0111,1,0xf0110,0x12345678,0xf0010};
        constexpr unsigned bytes=sizeof(prefix)+sizeof(KnownTail)+sizeof(end);
        static_assert(bytes<=sizeof(commands),"CPU fixture");
        std::memcpy(commands,prefix,sizeof(prefix));
        std::memcpy(commands+sizeof(prefix)/4,KnownTail,sizeof(KnownTail));
        std::memcpy(commands+(sizeof(prefix)+sizeof(KnownTail))/4,end,sizeof(end));
        Tail t{};
        scratch=MatchTail(commands,bytes/4,8,0x7ff,t);
        if (!scratch) return;
    } else if (phase==4) {
        static unsigned ranges[DigitWire::Capacity];
        scratch=Layout(rehearsal,ranges);
        if (!scratch) return;
        static DamageDisplay::DetachedArena dry[MaxBatches];
        static u8 group[MaxBatches];
        u32 bytes=0;
        unsigned n=0;
        if (!ReserveBatches(scratch,0x31000000,0x40000,bytes,0x31040000,dry,group,n)) return;
        scratch=bytes;
    } else if (phase==5) {
        static constexpr DigitHost::Glyph pair[]={{0,0,.1f,0,0,.1f,0xff328cff,DigitHost::HaloBit,0},
            {0,0,.1f,0,0,.1f,0xff328cff,1,0},{0,0,.1f,0,0,.1f,0xff328cff,1,0},
            {0,0,.1f,0,0,.1f,0xff328cff,17,0}};
        u8 count;
        unsigned expected=PlanBatch(pair,4,count);
        scratch=BuildCommands({KnownTail,1,0},m,pair,count);
        if (count!=4 || scratch!=expected) return;
    }
    primeMask|=1u<<(phase-1);
}
