# From motion selection to a pose comparison

A prior guard study recorded a caller at 0x00CAC374 with return address 0x00CAC378. The call targets J12-19467. The observed motion 0x0583 is a useful anchor for that observation. Other motions may use the same entry.

| Selected row | Condition | Return |
| --- | --- | --- |
| 0 | r2 equals zero and the first halfword is available | 1 |
| 1 | Nonzero r2 or first halfword equals 0xFFFF | 2 |

The request does not count guard frames. Use the original motion observation, animation timing and the reaction path to investigate those. In the effect case, compare the input flags and parent pose before changing brightness or blending. The admission or scheduler witness alone cannot identify the final image.

## HRF007 · Select one of two motion rows and dispatch by control bits

J12-19467 at 0x00B0CFD0. Use row zero only when r2 is zero and the first halfword differs from 0xFFFF. Otherwise select row one. Each row spans 12 bytes. The high bit of word +4 takes precedence over bit 30. The paths reach 0x00AF55C4, 0x00AF1CE0 or 0x00AF54B4. Bytes +0x1D and +0x1C of the enclosing record gate follow-up work.

A sampled motion at one caller does not identify every action, GP window or reaction. The return is a row code, not a success Boolean.

## HRF008 · Run effect group update gates and refresh member flags

J12-19126 at 0x00AE54C4. The entry calls virtual slot +0x80, checks +0xF4 and the low count behind it at +0x74, and branches through several update gates. The active path reaches 0x00AE7C9C and stores an updated word at +0x118.

The adapter study considered this an outer scheduling point. That does not make every caller a safe plugin update clock.

## HRF009 · Pose route uses bit 17 of the word at +0x4C

Inside J12-05865 at 0x003B4028. With the bit clear, the branch jumps to 0x003B4CB0. The set route obtains a pointer at +0x14 and reads pose values including +0x30 and +0x70. The earlier MHXX study used a corresponding split as a comparison control.

The matched decision is local. Other effect families, later sorting, blending and brightness still need separate checks.

## HRF010 · Registration inserts a live owner into a 24-byte bucket

Inside J12-12557 at 0x0062F638. A null owner exits before mutation. The bucket is manager +0x14 plus 24 times the group. The old endpoint at bucket +0x10, if present, receives the new owner at +0xC. The new owner records the previous endpoint at +0x10 and replaces it in the bucket.

Registration does not prove a parent attachment, a later emission or a matching visible frame.

## HRF011 · The prepared pose path uses two transform helpers before a flag test

Inside J12-16570 at 0x00946844. The update consults +0x234 and reaches 0x00AD35E8 at 0x0094688C and 0x009468A4. The later flag check uses mask 0x8100. The historical correction separates preparation from the later blend.

The bounded sample does not establish a decoder for a descriptor byte. Keep the earlier unsupported interpretation out of action selection.
