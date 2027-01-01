# Attachment changes and action notifications

Resolve the [two pointers](pairs.md) before reading these fields. The action checks retain a partner only if the low three bits of the peer word at +4 are 1 or 2. This is separate from the raw ID and the current action test.

## Attachment

J12-14654 sets bit zero at S+0x1C9 for a non-null partner. With a zero second argument it also installs mode 3, a pointer, code 200 and a vector through J12-16529. For the exact scales tested, the vector is (0, 120 × d, 180 × d), where d is partner scale minus owner scale at S+0x1BC. Equal scales give zero. The notification fallback can instead install (0, 0, 80). An entry write is not a rendered attachment.

J12-14655 takes a different route. With a link and zero second argument, modes 1 through 5 combine the middle orientation component modulo 65,536 and clear the other two. It clears the attachment mode even when the combination is skipped. Both tested arguments copy the partner word at S+0x624, pass −1 to J12-16287 and clear flag bit zero. A null partner bypasses these writes.

The scaled pair at S+0x7A40 and +0x7A42 receives a raw halfword for nonpositive input. For tested positive inputs the helper truncates the scaled value and enforces at least one. No frame or time conversion follows from this operation.

## Queen counters

J12-14706 can release another object at P+0x48. The current action pairs (7, 0x51), (7, 0x52), (0x10, 4) and (0x10, 5) suppress the early release. Group 0x10 notifications with tested IDs 0, 5 and 6 change flags independently of that guard. The final P+0x1B byte mirrors bits 1 and 2 of S+0x1C9.

In J12-14683 the corresponding value 1 or 2 advances a float at P+0x1C by actor +0x14. With increment one, value 1 advances to 2 on reaching 3,000, or 2,400 for the tested signed quest codes 2 and 3. The byte 0xFF follows the signed lower path. Value 2 advances to 3 at 900. The accumulator resets on transition. This describes a comparison after addition. It does not supply a conversion to seconds.

[Replay](../../tools/partners_probes.py) covers 896 Queen notification cases per region, 64 Seltas notification cases and 64 Queen update cases. It samples distinct dispatch groups. Most action IDs, the virtual effects and complete joint animation remain outside that coverage.
