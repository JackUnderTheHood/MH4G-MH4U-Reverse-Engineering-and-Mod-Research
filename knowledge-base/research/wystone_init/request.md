# Effect submission and the second request

The activation tail reaches WPF011 at JPN `0x00B20018`, USA `0x00B37244` and EUR `0x00B37294`. It builds the effect first, then sends a second request carrying an actor and area. A working effect alone cannot prove that the second queue accepted a row.

The first call uses the native constructor ODF027. In the outgoing descriptor, the halfwords at `+6` and `+8` are 1 and 118, the flags at `+12` are `0x2001` and `+16` holds a shifted bit. Activation supplies index zero. Tests at indices 1, 2 and 7 change the mask and leave bytes `+0x58` through `+0x5A` at 1, 1, 0. The actor link at `+0x5C` is followed by a zero word. The [submission endpoint](../owners/requests.md) is controlled.

The second wrapper J12-04391 resolves a link from actor `+0xD90` and tests the requested area. WPF012 and WPF013 admit indices 0 through 10. The activation wrapper requests zero. WPF014 admits an exact match or requested 255. The reverse wildcard test fails. With area 3, requested area 4 suppresses the second insertion while the effect request still occurs. A null actor link has the same split result.

WPF015 scans 64 records starting at manager `+0xD0`. The first free 36-byte row gets route 7, mode 2, key 425, two copies of the actor word, a low halfword option and the retained link. The allocator skips a full bank. A separate sweep moves the first free position across the whole range and checks untouched neighbors. No consumer or audible output is established.

The three controlled paths reach the same wrapper behavior from the activation request. The reference lacks an applicable European interval for J12-04391, so it stays at C. The independently anchored callees have their own entries and grades.
