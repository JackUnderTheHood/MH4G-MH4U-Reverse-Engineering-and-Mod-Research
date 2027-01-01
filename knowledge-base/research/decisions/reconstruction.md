# Which metadata survives settlement?

Use `DMF008` at J12-15796 before following [the HP consumers](../vitality/README.md). A valid header and a call to the sum are different observations.

1. The factor service runs first. State bytes `+0xAA8` and `+0xAAB` clear even when the next gate fails.
2. The session restriction or a nonzero `+0x79B8` returns zero. In mode two, test the current actor and ignore the ordinary gate pair. A missing actor passes this restriction test. Other modes check the system flag and the two local bytes.
3. The reset helper has its own gates. On acceptance the virtual request precedes clearing `+0x78B8`. The remaining two requests are distinct. Phase two suffices. Phase one also requires a nonpositive signed word at quest `+0x803C`. The phase byte moves from `+0xAD28` to `+0xAD2A` overseas.
4. Use the current area and the nonzero key at state `+0x5F3`. Search again for each accessor. Null entries are skipped. The first matching pair wins.
5. Only a kind-six record sets `+0xAA8` to one. The low byte at record `+0x18C` goes to `+0xAAB` and the low half at `+0x190` to `+0xAAC`. The child result goes to `+0xAAA`. A missing child or minus-one lookup result gives zero. Index zero succeeds.
6. The sum can run after a record miss. Its return value survives clearing the eight bytes starting at `+0x54C` and the byte at `+0x7E71`. A rejected outer gate bypasses these late clears.

The test seeds stale values in the header. On a miss, `+0xAAA` and `+0xAAC` can retain old data and `+0xAA9` is never consumed here. Check the validity byte first. The factor update, child service and sum use controlled returns. The test does not infer final HP from this return or declare that a displayed number is correct.
