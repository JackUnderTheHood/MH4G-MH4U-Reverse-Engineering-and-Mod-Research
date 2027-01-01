// The resource table owns each material allocation. A recipient only copies its address and length.
constexpr unsigned MaterialRecords = 8;
constexpr u32 MaterialBytes = 4096;
struct MaterialReceipt {
    u32 resource, output, bytes, ordinal;
    u32 commands[MaterialBytes / sizeof(u32)];
};
struct MaterialLoad {
    u32 stack, owner, header, resources, resourceCount, recipients, recipientCount;
};
MaterialLoad materialLoad{};
MaterialReceipt materialReceipts[MaterialRecords]{};
unsigned materialReceiptCount;
u32 materialRepublished, materialDestroying;

void ObserveMaterialLifetime(Point point, const ReplayFrame &f) {
    const bool available = !materialLoad.stack && !materialOpen && !materialUnmatched && !materialDestroying;
    TouchMaterialPublications();
    materialLoad = {};
    materialReceiptCount = 0;
    if (point == MaterialDestroy) ++materialDestroying;
    if (point == MaterialDestroyEnd && materialDestroying) --materialDestroying;
    if (point != MaterialLoadBegin || !available || !(tracked | detachedLeasedSlots)) return;
    const u32 owner = f.r[4], header = f.r[0];
    if (f.r[5] || !Readable(owner,0x80) || Word(owner+0x64) != header || !Readable(header,0x20)) return;
    const u32 resources = Word(header+0x1c), resourceCount = Word(header+0x14);
    const u32 recipients = Word(header+0x18), recipientCount = Word(header+0x10);
    if (resources != Word(owner+0x78) || resourceCount != Word(owner+0x7c) ||
        resourceCount > 0x01000000 / 24 || recipientCount > 0x01000000 / 4 ||
        !Readable(resources,24*resourceCount) || !Readable(recipients,4*recipientCount)) return;
    materialLoad = {reinterpret_cast<u32>(&f+1),owner,header,resources,resourceCount,recipients,recipientCount};
}

bool MaterialOrdinal(const MaterialPublication &p, const ReplayFrame &f, u32 &ordinal) {
    const auto &load = materialLoad;
    // BCBA24 saves nine registers and then reserves 36 local bytes.
    if (!load.stack || p.stack + 72 != load.stack || f.r[10] != load.owner || !Readable(p.stack+36,36) ||
        Word(p.stack+36) != load.owner || Word(p.stack+68) != 0xbcc654 ||
        !Readable(load.owner,0x80) || Word(load.owner+0x64) != load.header ||
        Word(load.owner+0x78) != load.resources || Word(load.owner+0x7c) != load.resourceCount ||
        !Readable(load.header,0x20) || Word(load.header+0x18) != load.recipients ||
        Word(load.header+0x10) != load.recipientCount || Word(load.header+0x1c) != load.resources ||
        Word(load.header+0x14) != load.resourceCount) return false;
    ordinal = Word(p.stack+40);
    if (ordinal >= load.recipientCount || !Readable(load.recipients+4*ordinal,4) ||
        Word(load.recipients+4*ordinal) != p.recipient || !Readable(p.recipient,16)) return false;
    const u32 index = Word(p.recipient+4);
    return index < load.resourceCount && p.resource == load.resources + 24*index;
}

bool MatchesMaterial(const MaterialPublication &p, const ReplayFrame &f, const MaterialReceipt &seen) {
    u32 ordinal;
    return seen.resource == p.resource && seen.output == p.output && seen.bytes == p.bytes &&
           MaterialOrdinal(p,f,ordinal) && ordinal > seen.ordinal &&
           SeparateMaterialStorage(p,p.output,p.bytes) &&
           !std::memcmp(seen.commands,reinterpret_cast<const void *>(p.output),p.bytes);
}

bool EnterMaterialRepublish(MaterialPublication &p, const ReplayFrame &f) {
    for (unsigned i = 0; i < materialReceiptCount; ++i) {
        if (MatchesMaterial(p,f,materialReceipts[i])) {
            p.receipt = i + 1;
            return true;
        }
    }
    return false;
}

void RememberMaterial(const MaterialPublication &p, const ReplayFrame &f) {
    u32 ordinal;
    if (materialReceiptCount == MaterialRecords || p.bytes > MaterialBytes || !MaterialOrdinal(p,f,ordinal)) return;
    auto &seen = materialReceipts[materialReceiptCount];
    seen.resource = p.resource;
    seen.output = p.output;
    seen.bytes = p.bytes;
    seen.ordinal = ordinal;
    std::memcpy(seen.commands,reinterpret_cast<const void *>(p.output),p.bytes);
    if (!RegisterOnlyMaterial(reinterpret_cast<u32>(seen.commands),p.bytes) ||
        std::memcmp(seen.commands,reinterpret_cast<const void *>(p.output),p.bytes)) return;
    ++materialReceiptCount;
}
