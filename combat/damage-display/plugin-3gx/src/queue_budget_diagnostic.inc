// Included inside the retirement adapter's state lock.
constexpr u32 QueueDiagnosticEntries = 4;
constexpr u32 QueueDiagnosticMagic = 0x5142444d;

struct QueueDiagnosticReceipt {
    Reference reference;
    u32 generation, serial, handle, table, cursor, required, published, acked, digest;
    u32 operation[7];
};
struct QueueDiagnosticObject {
    u32 address, header[8], trackedId;
};
struct QueueDiagnosticEntry {
    u32 entry[2], packet[8], binding[7], wrappers[2][7];
};
struct QueueDiagnosticPeer {
    u32 generation, span[4];
    Reference last;
    QueueDiagnosticReceipt receipt;
};
struct QueueHitRoster {
    QueueDiagnosticObject prefix[4];
    u32 rest[124];
};
struct QueueBudgetRoster {
    QueueDiagnosticObject members[FullWakeQueueLimit];
};
struct QueueDiagnosticRecord {
    u32 magic, version, size, build, bootLow, bootHigh;
    u32 slot, status, terminal, driver, stamp, roster, depth, packetCount, copyCount, examined;
    u32 generation, map[3], span[4], gxFrame, gxNode, gxHandle, gxTable, gxSerial, gxRequired, gxPublished, gxAcked;
    CompactQueueCheck refusal;
    Reference last;
    QueueDiagnosticReceipt receipt;
    union {
        QueueBudgetRoster budgetRoster;
        QueueHitRoster hitRoster;
    };
    u32 nativeCapacity, hitRender, firstContact, lastContact, activeContacts;
    QueueDiagnosticPeer peer;
    QueueDiagnosticEntry entries[QueueDiagnosticEntries];
};
static_assert(sizeof(QueueDiagnosticEntry)==31*sizeof(u32), "queue entry wire layout");
static_assert(sizeof(QueueDiagnosticReceipt)==21*sizeof(u32), "queue receipt wire layout");
static_assert(offsetof(QueueDiagnosticRecord,entries)==266*sizeof(u32), "queue diagnostic prefix layout");

enum QueueDiagnosticStatus : u32 { QueueCaptured = 1, QueueCaptureTooLarge, QueueCaptureUnreadable, QueueCaptureChanged };
QueueDiagnosticRecord queueBudgetRecords[2]{};
QueueDiagnosticReceipt queueBudgetReceipts[2]{};
// 0 open, 1 captured, 2 writing, 3 written, 4 I/O failure.
std::atomic<u32> queueBudgetState[2]{};

void ReadQueueBindingHeader(u32 address, u32 (&out)[8]) {
    constexpr u32 offsets[] = {0,4,0x10,0x14,0x1c,0x20,0x1a4,0x1a8};
    for (unsigned i=0; i<8; ++i) out[i]=Word(address+offsets[i]);
}

void NoteQueueBudgetP3d(unsigned slot, const Reference &reference, const Operation &op, u32 cursor) {
    if (slot!=1 && slot!=5) return;
    const unsigned index = slot==1 ? 0 : 1;
    auto &receipt = queueBudgetReceipts[index];
    receipt = {reference,detachedGenerations[slot],admissionSerial.load(std::memory_order_relaxed),
               frame.handle,frame.table,cursor,frame.required,frame.published,frame.acked|(1u<<reference.ordinal),op.digest,{}};
    std::memcpy(receipt.operation,op.fields,sizeof(receipt.operation));
}

void ReadQueueDiagnosticWords(u32 address, u32 *out, unsigned count) {
    for (unsigned i=0; i<count; ++i) out[i]=Word(address+4*i);
}

bool ReadQueueDiagnosticEntry(u32 address, const u32 (&header)[8], u32 payloadPrefix, QueueDiagnosticEntry &out) {
    const auto within = [&](u32 ptr, u32 bytes) {
        return !(ptr&3) && ptr>=header[2]+payloadPrefix && bytes<=header[3] && ptr-header[2]<=header[3]-bytes;
    };
    ReadQueueDiagnosticWords(address,out.entry,2);
    const u32 packet = out.entry[1];
    if (!within(packet,28)) return false;
    ReadQueueDiagnosticWords(packet,out.packet,7);
    const u32 tag = (out.packet[0]>>24)&15;
    if (tag>1 || (tag==1 && !within(packet,32))) return false;
    if (tag==1) out.packet[7]=Word(packet+28);
    if (!within(out.packet[4],28)) return false;
    ReadQueueDiagnosticWords(out.packet[4],out.binding,7);
    if (!out.binding[0]) return false;
    for (unsigned i=0; i<2; ++i) {
        const u32 wrapper = out.binding[4*i];
        if (!wrapper) continue;
        if (!Readable(wrapper,28)) return false;
        ReadQueueDiagnosticWords(wrapper,out.wrappers[i],7);
    }
    return true;
}

QueueDiagnosticObject &QueueDiagnosticObjectAt(QueueDiagnosticRecord &out, unsigned i) {
    return out.slot ? out.budgetRoster.members[i] : out.hitRoster.prefix[i];
}

QueueDiagnosticStatus ReadQueueDiagnosticPass(QueueDiagnosticRecord &out, bool compare,
                                              const QueueBindingObject *checked) {
    if (Word(DriverSlot)!=out.driver || Word(driver+0x6b90)!=out.stamp ||
        Word(driver+0x6bf0)!=out.roster || Word(driver+0x6bf4)!=out.depth ||
        admissionSerial.load(std::memory_order_relaxed)!=out.gxSerial || CurrentMapChange())
        return QueueCaptureChanged;
    if (!Readable(out.roster,4*out.depth)) return QueueCaptureUnreadable;
    const u32 payloadObjects = out.slot ? out.depth : 4;
    for (u32 i=0; i<out.depth; ++i) {
        const u32 address = Word(out.roster+4*i);
        if (i>=payloadObjects) {
            if (compare && address!=out.hitRoster.rest[i-4]) return QueueCaptureChanged;
            if (!compare) out.hitRoster.rest[i-4]=address;
        } else if (compare) {
            if (address!=QueueDiagnosticObjectAt(out,i).address) return QueueCaptureChanged;
        } else {
            QueueDiagnosticObjectAt(out,i).address=address;
        }
    }
    for (u32 i=0; i<payloadObjects; ++i) {
        auto &object = QueueDiagnosticObjectAt(out,i);
        const u32 address = Word(out.roster+4*i);
        if (address!=object.address) return QueueCaptureChanged;
        u32 h[8];
        if (!Readable(address,0x1ac)) return QueueCaptureUnreadable;
        ReadQueueBindingHeader(address,h);
        if (compare) {
            if (std::memcmp(h,object.header,sizeof(h))) return QueueCaptureChanged;
        } else {
            std::memcpy(object.header,h,sizeof(h));
            if (i<out.examined && (address!=checked[i].address || std::memcmp(h,checked[i].header,sizeof(h))))
                return QueueCaptureChanged;
            for (const auto &copy : deferredCopies)
                if (copy.trace.cache==address && copy.trace.storage==h[2] && copy.trace.useStamp==h[1])
                    object.trackedId=copy.trace.id;
        }
    }
    u32 cursor = 0;
    for (u32 i=0; i<payloadObjects; ++i) {
        const auto &h = QueueDiagnosticObjectAt(out,i).header;
        if (h[0]!=CacheTable || !h[1] || h[3]>0x80000 || h[4]!=h[2] || h[5]<=h[2] ||
            ((h[5]-h[2])&7) || !Readable(h[2],h[3])) return QueueCaptureUnreadable;
        const u32 capacity = (h[5]-h[2])/8;
        const u32 original = (h[6]>>7)&0xfff, replay = (h[6]>>19)&0xfff;
        const u32 prefix = 16*capacity+4*((capacity+31)/32);
        if (!original || original>capacity || replay>original || capacity>CacheScanLimit ||
            h[7]!=h[5]+8*capacity || prefix>h[3]) return QueueCaptureUnreadable;
        if (original+replay>QueueDiagnosticEntries-cursor) return QueueCaptureTooLarge;
        const u32 counts[] = {original,replay};
        for (unsigned phase=0; phase<2; ++phase) {
            for (u32 j=0; j<counts[phase]; ++j) {
                QueueDiagnosticEntry row{};
                if (!ReadQueueDiagnosticEntry(h[4+phase]+8*j,h,prefix,row))
                    return compare ? QueueCaptureChanged : QueueCaptureUnreadable;
                if (compare) {
                    if (std::memcmp(&row,&out.entries[cursor],sizeof(row))) return QueueCaptureChanged;
                    out.copyCount=cursor+1;
                } else {
                    out.entries[cursor]=row;
                    out.packetCount=cursor+1;
                }
                ++cursor;
            }
        }
    }
    return QueueCaptured;
}

#include "queue_fade_diagnostic.inc"
