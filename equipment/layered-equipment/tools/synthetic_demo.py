"""Demonstrate a compact name table with entirely invented equipment labels."""

import json
import struct

from romfs_names import hash_words, pack, unpack


def main():
    entries = ["Sample cap", "Sample cap", "Sample coat"]
    table = pack(entries, 1, expected_count=len(entries))
    words = hash_words(table)
    readback = unpack(table, 1, expected_count=len(entries), expected_hash=words)
    offsets = struct.unpack_from(f"<{len(entries)}I", table, 16)
    print(json.dumps({"table": "synthetic TM5N", "count": len(entries),
                      "unique_strings": len(set(offsets)), "native_word_hash": f"0x{words:08x}",
                      "readback": readback}, indent=2))


if __name__ == "__main__":
    main()
