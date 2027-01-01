#pragma once
#include <stdint.h>

namespace GpNestedConsumer {

constexpr uint32_t MaxDepth = 12;
constexpr uint32_t MaxEntries = 4096;

struct Result {
    uint32_t top_valid=0, entries_visited=0, entry_limit_hit=0, max_depth=0;
    uint32_t containers_seen=0, valid_containers=0, invalid_containers=0, depth_overflows=0;
    uint32_t pointer_matches=0, exact_matches=0;
    uint32_t target_depth=0, target_index=0, target_entry=0, target_command=0;
    uint32_t owner_entry=0, owner_command=0, child_base=0, child_count=0, child_end=0;
    uint32_t child_bounds_valid=0;
};

struct Frame {
    uint32_t base, cursor, end;
    uint32_t owner_entry, owner_command, child_count;
};

template <typename Memory>
inline Result Scan(const Memory &memory, uint32_t nativeDepth, uint32_t cursor, uint32_t end,
                   uint32_t targetCommand, const uint32_t targetWords[8]) {
    Result result;
    if (nativeDepth>=MaxDepth || cursor>end || (end-cursor)%8 ||
        (end-cursor)/8>MaxEntries || (cursor!=end && !memory.Range(cursor,end-cursor))) return result;
    result.top_valid=1;
    result.max_depth=nativeDepth;
    Frame frames[MaxDepth]={{cursor,cursor,end,0,0,0}};
    uint32_t frame=0;
    while (true) {
        Frame &current=frames[frame];
        if (current.cursor>=current.end) {
            if (!frame) break;
            --frame;
            continue;
        }
        if (result.entries_visited>=MaxEntries) {
            result.entry_limit_hit=1;
            break;
        }
        const uint32_t entry=current.cursor;
        current.cursor+=8;
        ++result.entries_visited;
        const uint32_t command=memory.Word(entry+4);
        if (command==targetCommand) {
            ++result.pointer_matches;
            if (memory.Range(command,32)) {
                bool exact=true;
                for (uint32_t i=0;i<8;++i)
                    if (memory.Word(command+i*4)!=targetWords[i]) exact=false;
                if (exact) {
                    ++result.exact_matches;
                    if (!result.target_entry) {
                        result.target_depth=nativeDepth+frame;
                        result.target_index=(entry-current.base)/8;
                        result.target_entry=entry;
                        result.target_command=command;
                        result.owner_entry=current.owner_entry;
                        result.owner_command=current.owner_command;
                        result.child_base=current.base;
                        result.child_count=current.child_count;
                        result.child_end=current.end;
                        result.child_bounds_valid=frame!=0;
                    }
                }
            }
        }
        if (!memory.Range(command,4) || ((memory.Word(command)>>24)&0xF)!=6) continue;
        ++result.containers_seen;
        if (!memory.Range(command,16)) {
            ++result.invalid_containers;
            continue;
        }
        const uint32_t childBase=memory.Word(command+8);
        const uint32_t childCount=memory.Word(command+12);
        if (childCount>MaxEntries || childBase>0xFFFFFFFFu-childCount*8u ||
            (childCount && !memory.Range(childBase,childCount*8u))) {
            ++result.invalid_containers;
            continue;
        }
        ++result.valid_containers;
        if (!childCount) continue;
        if (nativeDepth+frame+1>=MaxDepth) {
            ++result.depth_overflows;
            continue;
        }
        if (result.entries_visited+childCount>MaxEntries) {
            result.entry_limit_hit=1;
            continue;
        }
        ++frame;
        const uint32_t childEnd=childBase+childCount*8u;
        frames[frame]={childBase,childBase,childEnd,entry,command,childCount};
        if (nativeDepth+frame>result.max_depth) result.max_depth=nativeDepth+frame;
    }
    return result;
}

}
