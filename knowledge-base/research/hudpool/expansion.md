# When requested text actually gets children

For an authored tag 3, the record holds a position at `+0x14` and two words at `+0x18` and `+0x1C`. The constructor loads the **second** word. A controlled label with two characters and words seven and two gives a logical length of two. The high byte of the word at `+0x78` supplies the four [copy switches](../letters/lines.md). The request is the length times one plus the number of enabled copies. An unexpanded label can have a large request with zero live leaves.

Bit four of manager `+0x15C` allows immediate expansion when text is present. The controlled test reserves spare links and ordinary leaves, switches the option on and off, and checks zero, one and two labels. Budget for the resulting copies before enabling this path.

For direct text, the [synthetic driver](../../tools/hudpool_probes.py) builds the manager and its banks, registers a slot, takes a pair and calls the [direct wrapper](../typeset/inputs.md). It requests one, two, three or five alternating characters, shrinks to one and repeats the original request. Both owner slots are exercised. The native builder assigns all ordinals. The caller supplies no leaf indices.

The two synthetic metrics produce widths 9 and 16 and a common height of 20. Each 80-byte CPU destination receives its own origin and dimensions. A separate 32-byte stream identifies the ordinal. A guard record stays untouched. Finally the owner walk releases every child and the pool cursors return to zero. This is a controlled CPU path with modeled fonts and services. It does not establish the final appearance or timing of a damage digit.
