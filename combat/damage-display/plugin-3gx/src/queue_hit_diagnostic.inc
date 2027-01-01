// Included after the common snapshot writer.
struct QueueHitTransition {
    u32 highFrame, highDepth, lowFrame, lowDepth, lowFirst, lowLast, lastActiveFrame;
};
static_assert(sizeof(QueueHitTransition)==7*sizeof(u32), "hit queue transition layout");
QueueHitTransition queueHitTransition{};

__attribute__((noinline)) void CaptureHitQueue(u32 stamp, u32 render, u32 first, u32 last, u32 active, u32 depth) {
    auto &out = queueBudgetRecords[1];
    new (&out.hitRoster) QueueHitRoster{};
    out.stamp=stamp;
    out.roster=Word(driver+0x6bf0);
    out.depth=depth;
    out.nativeCapacity=Word(driver+0x6bf8);
    out.hitRender=render;
    out.firstContact=first;
    out.lastContact=last;
    out.activeContacts=active;
    RecordQueueDiagnostic(out,nullptr);
    queueHitTransition.highFrame=stamp;
    queueHitTransition.highDepth=depth;
    queueBudgetState[1].store(1,std::memory_order_release);
}

void NoteHitQueue(u32 stamp, u32 render, u32 first, u32 last, u32 active, u32 depth) {
    if (sceneIdle || !active) return;
    auto &transition = queueHitTransition;
    if (!transition.highFrame) {
        if ((first || last) && depth>=4) CaptureHitQueue(stamp,render,first,last,active,depth);
        return;
    }
    if (transition.lowFrame || transition.lastActiveFrame) return;
    const auto &out = queueBudgetRecords[1];
    if (driver!=out.driver || s32(stamp-out.stamp)<=0) {
        transition.lastActiveFrame=out.stamp;
        return;
    }
    if (depth>=1 && depth<=2 && !CurrentMapChange() &&
        mapStart==out.map[0] && mapLength==out.map[1] && mapDelta==out.map[2]) {
        transition.lowFrame=stamp;
        transition.lowDepth=depth;
        transition.lowFirst=first;
        transition.lowLast=last;
    }
}
