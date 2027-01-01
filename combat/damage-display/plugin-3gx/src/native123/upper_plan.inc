// The HUD writer and the transfer worker already serialize glyphs and
// commands under the mailbox. These functions do not own an allocation,
// consume a pending pose, choose a mesh, or publish a GX record.
struct UpperPlan {
    DamageDisplay::DetachedArena lists[MaxBatches];
    u8 batch[MaxBatches];
    unsigned chunks;
    u32 end;
};

__attribute__((noinline,noclone)) bool ResolveUpper(PeerWindow& view,const BuilderHeader& h,
        u32 surface,Tail& tail,Replay& replay,D1::Pass* trace) {
    if (!R(h.list,h.size)) return view.Reject(24,h.list,h.size);
    if (h.list+h.size!=h.cursor) return view.Reject(25,h.list+h.size,h.cursor);
    if (trace) { trace->stage=3; D1::scans.fetch_add(1); }
    u32 clear=0;
    if (!EarlierInputs(h.table,h.ordinal,h.size,clear,replay)) return false;
    if (trace) trace->stage=4;
    return MatchTail(reinterpret_cast<const u32*>(h.list),h.size/4,surface,clear,tail,trace,h.ordinal);
}

// Reserve in local arithmetic only. Read each live field at the same
// point as P5 and always revalidate the builder before publication.
__attribute__((noinline,noclone)) bool PlanUpper(const DigitWire::Frame& frame,
        const BuilderHeader& h,u32 node,u32 cursorAddress,UpperPlan& out,D1::Pass* trace) {
    static unsigned ranges[DigitWire::Capacity];
    const unsigned count=Layout(frame,trace?ranges:nullptr);
    if (trace && frame.count<=DigitWire::Capacity) {
        for (unsigned i=0,first=0;i<frame.count;++i) {
            const auto& n=frame.numbers[i];
            const unsigned end=ranges[i];
            unsigned ink=0,alpha=0;
            for (unsigned j=first;j<end;++j) if (glyphs[j].digit & DigitHost::FillBit) {
                ++ink;
                alpha=glyphs[j].color>>24;
            }
            D1::Log(11,trace->id,poseStamp,n.contact,n.amount,n.rgba>>24,alpha,
                    D1::Bits(n.x),D1::Bits(n.y),first,end,ink);
            first=end;
        }
    }
    if (!count) return false;
    if (trace) trace->stage=7;
    const u32 base=Word(node+4),length=Word(node+8),limit=Word(cursorAddress+4);
    u32 used=Word(node+12);
    if (used!=Word(node+20) || h.cursor!=base+used) return false;
    out.chunks=0;
    if (!ReserveBatches(count,base,length,used,limit,out.lists,out.batch,out.chunks)) return false;
    const unsigned slots=out.chunks+1;
    const u32 next=h.table+28*h.ordinal;
    if (h.ordinal+slots>h.capacity || h.ordinal+slots>48 || !R(next,28*slots)) return false;
    for (unsigned i=0;i<7*slots;++i) if (Word(next+4*i)) return false;
    out.end=base+used;
    return true;
}

__attribute__((noinline,noclone)) bool RecordsStable(u32 node,u32 cursorAddress,
        const BuilderHeader& h,const Replay& replay) {
    return Word(cursorAddress)==h.cursor && Word(node+32)==h.ordinal &&
           Word(node+24)==h.table && !Word(node+36) && !Word(node+40) &&
           replay.Stable() && PlainRecord(h.prev,h.list,h.size,0);
}
