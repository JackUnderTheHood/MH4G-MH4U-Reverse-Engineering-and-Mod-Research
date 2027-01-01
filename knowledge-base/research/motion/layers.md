# Which clock does a motion hook see?

Read the pair at the same point in an update. On a normal tick, the engine saves the old cursor before advancing. After that tick the primary layer's **updated position is actor +0x28C**, and the **pre-advance position is actor +0x290**. Older Valor notes had those labels reversed. The [step](../../../weapons/charge-blade/valor/src/valor_steps.inc) and [fast morph](../../../weapons/charge-blade/valor/src/valor_ed.cpp) implementations read different members. This correction leaves the established input and guard windows intact.

## Separate the entries

| Entry | JPN | USA | EUR | Tested role |
| --- | --- | --- | --- | --- |
| J12-16549 | 0x00941110 | 0x00957A28 | 0x00957A60 | Schedule work, then tail-transfer |
| J12-16550 | 0x00941234 | 0x00957B4C | 0x00957B84 | Change the layer count and size track buffers |
| J12-16551 | 0x00941544 | 0x00957E5C | 0x00957E94 | Process pending bindings |
| J12-16565 | 0x009454E8 | 0x0095BE00 | 0x0095BE38 | Prepare clamped sampling bounds |
| MCF005 | 0x00941CD8 | 0x009585F0 | 0x00958628 | Advance cursors and collect interval events |

The last entry is inside the historical J12-16551 span. The wrapper can reach it without calling the binding entry. On the tested path it calls J12-16565 first. A separate call at wrapper +0x40 goes to the binding entry only if the pending bit is set. The [replay](../../tools/motion_probes.py) finds each wrapper from the programs and checks the relative targets again. It names four index entries. The internal target has its own evidence ID.

Keep this separate from the older setup question at 0x00941334. The layer-count operation returns before that address. Its existence does not establish an incoming edge to the next block. See [XF048–050](../methods/entry-provenance.md).

## Work from the layer base

Start at actor +0x240 and add 0x130 for each layer. Read the count at actor +0x234. The wrapper requires the link at actor +0xF0 and a nonzero count. Tests change the count from zero to three with a sentinel layer after the requested range. They also check the inactive link. The count setter releases previous track buffers when its conditions are met, requests 52 bytes per track at alignment 16, clears the returned region and sets **mask 0x02**. Each pointer sits at layer +0x128. The allocation provider is simulated.

- **Sampling bounds.** With actor +0x238 bit 29 set, the tested preparation route writes clamped positions at layer +0x64 and +0x68. A motion of 65535 skips them. The actor step at +0x14 times layer +0x5C predicts the signed advance. An empty binding fixture uses no live skeleton or external track data.
- **Playback.** The ordinary path snapshots layer +0x4C into +0x50, then advances +0x4C. The end is +0x54. The signed step is saved at +0x18. With mode mask 0x10 at +0x0C the cursor stays put and the earlier interval result survives.
- **Events.** Four sources start at +0xF8. For a present source, count +0x40 and pointer +0x44 describe mask and duration pairs. The normal path saves the outgoing mask words from +0x108 through +0x114 into the bank at +0x118 before accumulating new hits. A stable position alone cannot tell whether a prior mask survived.

## Discriminating examples

Each synthetic interval lasts one position. Its mask has bit (index modulo 32) set. Only the first source is present. The initial result is 0x80. End position is 90.

| Start | Step | Mode | New / prior | First mask |
| --- | --- | --- | --- | --- |
| 12 | 2 | 4 | 14 / 12 | 0x6000 |
| 12 | −2 | 4 | 10 / 12 | 0x1E00 |
| 12 | 0 | 4 | 12 / 12 | 0x1000 |
| 12 | 2 | 16 | 12 / 12 | 0x80 |
| 89 | 2 | 4 | 90 / 89 | 0x02000000 |
| 89 | 3 | 0 | 2 / 89 | 0x02000007 |

The negative case shows why reversing a forward interval assumption can lose events. The [AED comparison](../guard/aed-recovery.md) separately shows that evaluated pose data in its sample matched the prior cursor. An animation tick does not measure elapsed wall time. It does not establish what appeared on a particular display frame.

Run [the entry tests](../../tools/entry_checks.py) with the three stock programs to repeat 136 launches per region. The CPU uses synthetic constant pages, a fake service for allocation and no external game process. The [evidence](findings.tsv) records the individual reads, writes, masks and correction.
