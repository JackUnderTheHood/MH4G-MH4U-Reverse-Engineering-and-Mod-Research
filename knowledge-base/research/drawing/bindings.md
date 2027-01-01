# Identify the state a packet actually references

Track the draw context through J12-11710 and J12-11713. Record the cache pointers before and after each call. A successful call may reuse previous data. The four main pointers in a [span](spans.md) have different refresh conditions.

| Packet | Context pointer | Condition tested | Copied / allocated bytes |
| --- | --- | --- | --- |
| `+4` | `+0x1D8` | `+0x128` bit 3 | 56 / 64 |
| `+8` | `+0x1CC` | `+0x15C` high pair nonzero | 20 / 32 |
| `+0x0C` | `+0x1D0` | `+0x188` bit 0 | 28 plus four per dependency / aligned to 16 |
| `+0x10` | `+0x1D4` | `+0x180` nonzero | 28 / 32 |

J12-11702 can change the two targets at context `+0x120` and `+0x124`. For a matching pair, option and low mode the tested repeated call leaves stamps alone. Changing the binding sets the frame flag. The first available target supplies a packed extent. The first-target path drops the top bit, while the second-only path preserves it. Verify both halfwords before interpreting a screen dimension.

A second comparison can allocate another 32 bytes. A mismatch between `+0x184` and `+0x114` replaces the latter and saves 28 bytes from `+0xFC` at the pointer in `+0x11C`. Three packed selectors at material `+40 + 28 × variant` can also update the short state. Read widths 10, 10 and 12 bits from low to high, skip a zero index and look up each active word in the table starting at context `+0x210`. Their destinations are `+0x160`, `+0x168` and `+0x164` in that order. The test varies all three, with variants zero, one and five.

## Program selection versus record refresh

[Program selection](../filters/programs.md) caches the complete token and variant. The draw fixture exercises four slots, four variants and all combinations of the two high program flags. A repeated selection keeps the old three cached words after the descriptor contents change. Switching just the variant or changing the full token while retaining the low twelve bits causes another lookup.

A dirty program causes a separate operation. Clear bit zero and copy the seven words starting at context `+0x188`, ending with the selected descriptor. Resolve the descriptor's index table at `+0x40` and count at `+0x44`. For each token, use the low twelve bits to pick the value in the context table. A 13-element vector takes 80 bytes, while 64 elements take 288. Check the [optional overrides](../combiner/overrides.md) before following the final pointer. Changing a dependency alone did not refresh the saved record in the second call of the control.

The [draw tests](../../tools/draw_probes.py) vary 16 combinations of refresh inputs at eight dependency lengths, test 216 additional material selections twice, and check the fallback allocation when the local interval is empty. For the historical no-hit cases and the distinction between packed and consumed work, read [the producer and consumer study](../renderer/producer-consumer.md). DPF045–DPF066 give the individual limits.
