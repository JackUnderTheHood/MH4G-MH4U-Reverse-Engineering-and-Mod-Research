# Why a successful effect request can still be empty

Use the [stock owner probes](../../tools/owner_probes.py) to separate a missing request, a rejected parent, a failed acquisition, a registered owner and a working generator. The last two stages can disagree. The same control runs on all three programs.

## Follow a request

1. Construct the packet at J12-21511. ORF008 through ORF018 identify offsets. Preserve the constructor defaults and the bytes outside its writes. In particular, a zeroed buffer has different masks, scale, mode and logical attachment.
2. At J12-21443 check the parent before calling the resource service. J12-21455 selects an area byte for that parent class. A value of 255 passes the tested area gate. Otherwise the comparison uses the full current-area word at session +0xC90. Flag 0x100 bypasses this comparison. Flag 0x200 can independently reject local requests. The control uses both matching and mismatching areas, all four bit combinations and four kinds. Kind 4 takes the opposite sense of the supplied local byte from kinds 1, 2 and 3.
3. J12-21409 uses the low byte of both halfword keys to look up a name. The tests use 1/94, 0/1, 16/14, 16/25 and 16/28 with a high bit added to each key. They check which name pointer reaches the service. They supply a resource instead of loading that name. Validate the category and index before calling. Truncating to a byte does not establish an array bound.
4. An absent resource stops the request. If the service returns an EFL but the pool is full, the temporary reference is released. On success the manager factory constructs the concrete owner. Follow [setup](construction.md) before following [registration](groups.md) and [attachment](attachment.md).
5. Inspect the resource, outcome flags, generator count, transform count and chain. A zero-row EFL returns a nonzero, registered, attached owner with +0xF0 bit 0x04000000. This control cannot produce particles.

## Correcting the chronology

The earlier [request account](../ring/request.md) put row creation after activation. The recorded execution order places J12-19126 upstream of group insertion. Its conditional call to J12-19138 sits there. J12-21484 applies options after attachment. ORF007 preserves the former claim in the correction index. Delayed creation must be checked on its own path.

An MEF lookup or an attached poison label can be checked separately in [motion effects](../effects/request-paths.md). Neither proves that an effect list resolved or that a draw appeared.
