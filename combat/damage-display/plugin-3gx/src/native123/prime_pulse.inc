// Arithmetic list addresses below are never read or submitted. Only
// records, node and cursor in plugin memory are dereferenced. The buffer
// manager, the live pose and both native append routines stay out of scope.
static bool ExercisePlan(const DigitWire::Frame& labels,bool light) {
    constexpr u32 base=0x31000000,bytes=0x40000,used=1024;
    static const u32 records[7*6]={1,base,used};
    const u32 table=reinterpret_cast<u32>(records);
    const u32 cursor[]={base+used,base+bytes};
    const u32 node[]={32,base,bytes,used,0,used,table,6,1,0,0};
    const auto n=reinterpret_cast<u32>(node), c=reinterpret_cast<u32>(cursor);
    const BuilderHeader h{table,1,6,table,base,used,cursor[0]};
    static UpperPlan dry;
    if (!PlanUpper(labels,h,n,c,dry,nullptr) || !RecordsStable(n,c,h,{})) return false;
    unsigned halos=0;
    for (unsigned i=0;i<dry.batch[0];++i)
        halos+=!!(glyphs[i].digit&DigitHost::HaloBit);
    if (light ? !halos : halos!=0) return false;
    Mesh mesh{};
    mesh.physical=0x25401000;
    return BuildCommands({KnownTail,1,0},mesh,glyphs,dry.batch[0])==dry.lists[0].bodyBytes;
}

static bool ExercisePulse(unsigned phase,IndependentOverlay::Layer& preview,DigitWire::Frame& labels) {
    if (phase==10) {
        preview.Clear();
        for (unsigned i=0;i<6;++i) {
            SharedAdapter::DamageEvent e{};
            e.contact=i+1;
            e.amount=i==5?106:11+i;
            e.hitzone=i&1?50:32;
            e.style=i==5?SharedAdapter::DamageStyle::ShellOrPhial:SharedAdapter::DamageStyle::PositiveCritical;
            e.point={float(i%3)*2.f,0.f,-100.f,1};
            if (!preview.Admit(e,0)) return false;
        }
    }
    ImpactCamera camera{};
    camera.view[0]=camera.view[5]=camera.view[10]=camera.view[15]=1.f;
    camera.projection[0]=camera.projection[5]=1.f;
    camera.projection[11]=-1.f;
    labels.count=0;
    const u32 age=phase==10?0:phase==11?67:960;
    RenderNumbers(preview,labels,camera,ImpactView::Ready,0,0,age,phase,1.f,0);
    if (phase==12) preview.Clear();
    if (!labels.count) return false;
    return phase==10 || ExercisePlan(labels,phase==11);
}
