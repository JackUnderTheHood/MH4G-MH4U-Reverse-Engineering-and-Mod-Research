# Retirement, rebuild and reference lifetime

Read the object base first. Spawn records, monster state and managed resources use different lifetimes even if a helper is called from the same gameplay feature.

A spawn record in state 3 or 4 preserves its cached delay. For another state, the write of 4 precedes the call and the store of s0. The signed halfword behind the selected delay record can come from fallback data. In 42 synthetic replays, changing record +3 alone left the result unchanged. Its scaling in the later update loop still needs a separate check.

The rebuild gate has an initialization path as well as an active path. Do not enqueue a hit simply because the latter reaches contribution accounting. The ledger in [damage arithmetic](../damage/damage-arithmetic.md) distinguishes those sources.

For managed resources the decrement acts on a word. Providing zero would wrap it, missing the zero transition. The manager chooses its synchronization helpers using manager +0x10 and a separate flag. The companion sweep follows later tests. A resource reference reaching zero here cannot replace a GPU completion fence.

## OPF012 · Enter spawn-record state 4 and cache the computed delay

J12-13493 at 0x00672864. If byte +8 is already 3 or 4, return without changing either field. Otherwise write 4, call 0x006784B8 and store its s0 result at +0x1C. That helper passes bytes +2 and +3 to the lookup. The observed lookup indexes by +2 alone. A signed halfword is converted to float.

This check does not establish time units or a successful retreat animation.

## OPF013 · Gate initial monster setup and a later lifecycle rebuild

J12-16493 at 0x0093641C. Clear state +0x1C6. A zero at +0x143 takes the initial path, writes one and reaches 0x00905020. State one and a nonzero manager byte +0x1379 admit the call to 0x0093691C. Its return precedes setting +0x1C6 and copying three words from state +0x1A8 to owner +0x8D20.

This is a lifecycle route. It cannot identify the hit responsible for a later contribution total.

## OPF014 · Run monster rebuild branches with conditional contribution replay

J12-16496 at 0x0093691C. Capture +0x1C8 and clear +0x1DB through +0xE28 before reset helpers. The path through 0x0093699C has further gates. If admitted, virtual slots +0xAC and +0xA0 bracket 0x008F8138. Other paths bypass that group and continue with separate lifecycle work.

No universal contribution replay. This cannot supply a hit-time queue event, a damage formula or a final-HP sample.

## OPF015 · Drop a managed resource reference and handle the zero transition

J12-21635 at 0x00BFBED8. Subtract one from resource +0x48. Only a zero result calls 0x00BF9A68. A later check can scan 128 pairs at manager +0xA4E8 in eight-byte steps, releasing a non-null companion and clearing the matching pair. The final transfer on the normal zero path goes through resource slot +4.

This proves a reference transition. Do not pass a null pointer or zero count. The last GPU use, destructor ABI and slot ownership outside the checked route remain unknown.
