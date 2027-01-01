// Admission owns these snapshots until the frame is replaced or its scratch is reused.
const u32 *publicationSources[Limit];
unsigned publicationSuffixParent;

__attribute__((noinline))
bool SameGxSnapshot(const u32 *copy, u32 address, u32 bytes) {
    constexpr u32 blockBytes = 160;
    const u32 bulk = (bytes / blockBytes) * blockBytes;
    const u32 stop = address + bulk;
    if (address != stop) {
#define GX_COMPARE_FIVE(compare) \
        "ldmia %[address]!, {r4-r8}\n" \
        "ldmia %[copy]!, {r9-r12, lr}\n" \
        compare " r4, r9\n" \
        "cmpeq r5, r10\n" \
        "cmpeq r6, r11\n" \
        "cmpeq r7, r12\n" \
        "cmpeq r8, lr\n"
        asm volatile(
            "1: "
            GX_COMPARE_FIVE("cmp")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            GX_COMPARE_FIVE("cmpeq")
            "bne 2f\n"
            "cmp %[address], %[stop]\n"
            "bne 1b\n"
            "b 3f\n"
            "2: mov %[address], #0\n"
            "3:"
            : [address] "+&r" (address), [copy] "+&r" (copy)
            : [stop] "r" (stop)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r11", "r12", "lr", "cc", "memory");
#undef GX_COMPARE_FIVE
    }
    if (!address) return false;
    for (u32 i = 0; i < bytes - bulk; i += sizeof(u32))
        if (Word(address+i) != *copy++) return false;
    return true;
}

// Both the capture and these readers run under the retirement lock. While
// the exact image is live, it supplies publication identity and glyph hashes.
u32 SnapshotDigest(unsigned ordinal) {
    const auto &op = frame.ops[ordinal];
    return Digest(reinterpret_cast<u32>(publicationSources[ordinal]), op.fields[2]);
}

bool GlyphFingerprintMatches(unsigned ordinal, u32 expected) {
    const u32 bit = 1u << ordinal;
    if (frame.snapshotMask & bit) return SnapshotDigest(ordinal) == expected;
    return (frame.digestMask & bit) && frame.ops[ordinal].digest == expected;
}

void PreservePublicationDigests() {
    const u32 preserve = frame.root ? frame.snapshotMask & ~frame.acked : 0;
    u32 needed = preserve;
    const u32 aliased = needed & frame.seededSuffixMask;
    if (aliased) {
        // The saved suffix was byte-equal to the end of this parent's snapshot.
        // Keep both the original prefix seed and the whole-parent fingerprint.
        const unsigned ordinal = __builtin_ctz(aliased), parent = publicationSuffixParent;
        const u32 bytes = frame.ops[ordinal].fields[2];
        const u32 prefixBytes = frame.ops[parent].fields[2] - bytes;
        frame.suffixSeed = Digest(reinterpret_cast<u32>(publicationSources[parent]), prefixBytes);
        const u32 hash = DigestSeeded(reinterpret_cast<u32>(publicationSources[ordinal]), bytes, frame.suffixSeed);
        frame.ops[parent].digest = frame.ops[ordinal].digest = hash;
        needed &= ~(aliased | (1u << parent));
    }
    for (; needed; needed &= needed - 1) {
        const unsigned ordinal = __builtin_ctz(needed);
        frame.ops[ordinal].digest = SnapshotDigest(ordinal);
    }
    frame.digestMask |= preserve;
    frame.snapshotMask = 0;
}

bool PublicationFingerprint(unsigned ordinal, const Operation &op, u32 address, u32 bytes) {
    const u32 bit = 1u << ordinal;
    // Exact equality revalidates the individual fingerprint from admission.
    // A replaced snapshot still requires a fresh hash of every submitted word.
    if (frame.snapshotMask & bit)
        return SameGxSnapshot(publicationSources[ordinal],address,bytes);
    const u32 seed = frame.seededSuffixMask & bit ? frame.suffixSeed : FingerprintInitial;
    return (frame.digestMask & bit) && DigestSeeded(address,bytes,seed) == op.digest;
}
