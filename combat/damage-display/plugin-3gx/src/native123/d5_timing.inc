// Independent of producer tickets. Life can run before admission or even
// with no draw. Never assign it to a neighboring GX ticket by proximity.
extern "C" u32 D5Recording() {return enabled.load(std::memory_order_relaxed);}
extern "C" void D5RecordLife(const D5LifeSample* p,u64 end,u32 reason) {
    Scope guard;
    if (!guard.on || enabled.load()!=p->run) return;
    if (end<p->start || end-p->start>UINT32_MAX ||
        (p->path==2 && (p->appearanceBegin<p->start || p->appearanceEnd<p->appearanceBegin ||
                        p->appearanceEnd>end))) {lost.fetch_add(1);return;}
    Log(18,p->run,0,u32(p->start),u32(p->start>>32),u32(end-p->start),p->path,
        reason,p->path==2?u32(p->appearanceBegin-p->start):0,
        p->path==2?u32(p->appearanceEnd-p->appearanceBegin):0);
}
