// Two scratch states owned by a single admission under the retirement lock.
// They apply only to the parent's verified, same-frame suffix.
constexpr u32 LongSavedWords = (64*1024)/sizeof(u32);
static_assert(sizeof(Register) == 2*sizeof(u32), "value and known bits in the shadow");
Register parentSuffixEntry[0x2b], parentSuffixExit[0x2b];
u32 matchedLongTails, divergentLongTails;

bool CheckLongTail(const u32 *commands, unsigned count, Register *current, u32 slots,
                   u32 follow, u32 &references, ListScan &scan, SavedGroupCursor &cursor) {
    // Consume only pure register writes before the first scalar draw. This
    // also handles two entries that initially differ but converge before use.
    for (; cursor.index < count && cursor.index < 64; cursor.Advance()) {
        const u32 word = cursor.Word(count);
        const u32 header=commands[word+1], reg=header & 0xffffu;
        if (SavedFullLoaderWrite(header)) {
            const Register written{commands[word],UINT32_MAX};
            current[reg-0x200]=parentSuffixEntry[reg-0x200]=written;
            continue;
        }
        if (header == 0xf022e || header == 0xf022f) {
            if (std::memcmp(current,parentSuffixEntry,sizeof(parentSuffixEntry))) break;
            if (!ReadLoaderGroup(commands+word,header,word,current,slots,follow,references,scan)) return false;
            cursor.Advance();
            if (references || scan.uncertain) break;
            // Every remaining byte equals its parent. The parent completed
            // with zero references and zero uncertain slots; the watched spans
            // and follow mask are still those of this single ReadOperations.
            std::memcpy(current,parentSuffixExit,sizeof(parentSuffixExit));
            cursor.index=count;
            ++matchedLongTails;
            return true;
        }
        const u32 last=reg + ((header >> 31) ? ((header >> 20) & 0x7ff) : 0u);
        if (reg < 0x200 || last > 0x22a) break;
        if (!ReadLoaderGroup(commands+word,header,word,current,slots,follow,references,scan) ||
            !ReadLoaderGroup(commands+word,header,word,parentSuffixEntry,slots,follow,references,scan)) return false;
    }
    ++divergentLongTails;
    return true;
}
