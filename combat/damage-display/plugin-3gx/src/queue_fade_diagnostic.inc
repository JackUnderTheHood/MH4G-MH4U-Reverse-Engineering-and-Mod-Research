// Included after the queue snapshot types and before the queue guards.
struct QueueRosterTraceRow {
    u32 stamp, gxFrame, node, queue, depth, capacity, completedIndexed, reason;
    u32 counts[RosterCauseCount-1];
};
static_assert(sizeof(QueueRosterTraceRow)==15*sizeof(u32), "roster trace layout");
QueueRosterTraceRow queueRosterTrace[3][SlotCount]{};

void NoteQueueRoster(unsigned slot, QueueTraceOrigin origin, QueueRosterCause cause,
                     u32 queue, u32 depth, u32 capacity, bool completedIndexed) {
    if (slot>=SlotCount || sceneIdle || !lifecycleActive.load(std::memory_order_relaxed)) return;
    auto &row = queueRosterTrace[origin][slot];
    row.stamp=Word(driver+0x6b90);
    row.gxFrame=frame.stamp;
    row.node=frame.node;
    row.queue=queue;
    row.depth=depth;
    row.capacity=capacity;
    row.completedIndexed=completedIndexed;
    row.reason=cause;
    ++row.counts[cause-1];
}

void SaveQueueDiagnosticBacking(unsigned slot, u32 &generation, u32 *span,
                                Reference &last, QueueDiagnosticReceipt &paired) {
    generation=detachedGenerations[slot];
    std::memcpy(span,vertices[slot],sizeof(vertices[slot]));
    last=lastReference[slot];
    const auto &receipt = queueBudgetReceipts[slot==1 ? 0 : 1];
    if (receipt.generation==generation && last.node &&
        std::memcmp(&receipt.reference,&last,sizeof(last))==0) paired=receipt;
}

bool StableQueueDiagnosticBacking(unsigned slot, u32 generation, const Reference &last) {
    return detachedGenerations[slot]==generation &&
           !std::memcmp(&lastReference[slot],&last,sizeof(last));
}

void RecordQueueDiagnostic(QueueDiagnosticRecord &out, const QueueBindingObject *examined) {
    out.driver=driver;
    out.map[0]=mapStart; out.map[1]=mapLength; out.map[2]=mapDelta;
    out.gxFrame=frame.stamp;
    out.gxNode=frame.node;
    out.gxHandle=frame.handle;
    out.gxTable=frame.table;
    out.gxSerial=admissionSerial.load(std::memory_order_relaxed);
    out.gxRequired=frame.required; out.gxPublished=frame.published; out.gxAcked=frame.acked;
    SaveQueueDiagnosticBacking(out.slot ? out.slot : 1,out.generation,out.span,out.last,out.receipt);
    if (!out.slot) SaveQueueDiagnosticBacking(5,out.peer.generation,out.peer.span,out.peer.last,out.peer.receipt);

    auto status = !out.slot && (out.nativeCapacity<out.depth || out.depth>128) ? QueueCaptureUnreadable :
                                                           ReadQueueDiagnosticPass(out,false,examined);
    if (status==QueueCaptured) status=ReadQueueDiagnosticPass(out,true,examined);
    if (status==QueueCaptured && !Readable(out.roster,4*out.depth)) status=QueueCaptureChanged;
    if (status==QueueCaptured) {
        for (u32 i=0; i<out.depth; ++i) {
            u32 h[8];
            if (!out.slot && i>=4) {
                if (Word(out.roster+4*i)!=out.hitRoster.rest[i-4]) status=QueueCaptureChanged;
                continue;
            }
            const auto &object = QueueDiagnosticObjectAt(out,i);
            if (Word(out.roster+4*i)!=object.address || !Readable(object.address,0x1ac)) {
                status=QueueCaptureChanged;
                break;
            }
            ReadQueueBindingHeader(object.address,h);
            if (std::memcmp(h,object.header,sizeof(h))) {
                status=QueueCaptureChanged;
                break;
            }
        }
        if (Word(DriverSlot)!=out.driver || Word(driver+0x6b90)!=out.stamp || Word(driver+0x6bf0)!=out.roster ||
            Word(driver+0x6bf4)!=out.depth || admissionSerial.load(std::memory_order_relaxed)!=out.gxSerial ||
            CurrentMapChange() || frame.stamp!=out.gxFrame || frame.node!=out.gxNode ||
            frame.handle!=out.gxHandle || frame.table!=out.gxTable || frame.required!=out.gxRequired ||
            frame.published!=out.gxPublished || frame.acked!=out.gxAcked ||
            !StableQueueDiagnosticBacking(out.slot ? out.slot : 1,out.generation,out.last) ||
            (!out.slot && (!StableQueueDiagnosticBacking(5,out.peer.generation,out.peer.last) ||
                           Word(driver+0x6bf8)!=out.nativeCapacity ||
                           Word(driver+0xa0+0x6af0)!=out.hitRender)))
            status=QueueCaptureChanged;
    }
    out.status=status;
}

__attribute__((noinline)) void CaptureQueueBudget(u32 backing, u32 queue, u32 count, u32 stamp,
        const QueueBindingObject *examined, u32 examinedCount, const CompactQueueCheck &failure, bool terminal) {
    if ((backing!=(1u<<1) && backing!=(1u<<5)) || sceneIdle ||
        !lifecycleActive.load(std::memory_order_relaxed) ||
        queueBudgetState[0].load(std::memory_order_relaxed)) return;
    auto &out = queueBudgetRecords[0];
    new (&out.budgetRoster) QueueBudgetRoster{};
    out.slot=backing==(1u<<1) ? 1 : 5;
    out.terminal=terminal;
    out.stamp=stamp;
    out.roster=queue;
    out.depth=count;
    out.examined=examinedCount;
    out.refusal=failure;
    out.refusal.reason=QueueBudget;
    RecordQueueDiagnostic(out,examined);
    queueBudgetState[0].store(1,std::memory_order_release);
}

#include "queue_hit_diagnostic.inc"
