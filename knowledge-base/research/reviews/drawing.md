# Sixteen rendering tables and the limits of a draw trace

Start with TRF004 through TRF019 in the [per-table review](../../data-tables/review.tsv). The historical name fixed123 identifies a controlled text test. Its snapshots, fixture replays, proposals and later visible runs do not form a single uninterrupted recording.

## Reconstruct the CPU path

| Question | Supported operation | Counterexample or open boundary |
| --- | --- | --- |
| Which descriptor was used? | The [producer](../renderer/producer-consumer.md) forms Q from the selected dependency count and indices. The packet keeps Q and a geometry binding separately. | A producer-only descriptor can have dependencies but no unit program. Copying its pointer is insufficient. |
| Which inputs were read? | The [consumer](../renderer/consumer-packets.md) can return on the same Q or skip the prelude on a matching key. Follow the token cursor at the actual branch. | Four apparent dependencies in one historical fixture alias a single 64-byte area. Counting four independent native allocations overstates the evidence. |
| Which output was written? | Use the old cursor for the destination. The backing case advances by 14 words. A separate case advances by six and uses three words from the selected input. | A snapshot can fall between stores. An unwritten location inside a reservation need not be corrupt. See TF129, TF133 and TF157–160. |
| How did the shader interpret it? | The [decoded structure](../renderer/glyph-shader.md) distinguishes fourteen vertex sections and six geometry sections, including four emission groups. There are thirteen input and output review rows. | The branch that would follow from controlled constants can differ from real state. A CPU upload alone does not determine effective attributes or final coverage. |
| Which pixels survived? | TF166 records a later visible result. TF170 compares two active observations with different visible outcomes. | A returning producer and increased counters can coexist with missing text. Check the target, eye, clip, texture and later overdraw before assigning a cause. |

Compare the old four-phase validation specification with the later [consumer evidence](../renderer/consumer-packets.md). A matched CPU tail can satisfy its instruction and output expectations without satisfying the separate resource, image or recovery criteria. In particular, a bounded run with borrowed inputs does not identify their last consumer. Preserve them until there is an independent lifetime argument.

## Preserve the gaps in the source tables

The short input-priority rows and the fourth resume row have one cell fewer than their headers require. Their topic and broad evidence category are readable. The boundary between a proposed step and its stopping condition is uncertain, so these records carry no executable instructions here. The shader block inventory has twenty populated rows and a blank line. The public summary retains the stage counts. Original command streams, shader code, backing data and session-specific addresses remain private.

For a new comparison, bind the resource generation, producer, packet, consumer and pass to the same draw before relating them to a screen result. A later visible test does not identify the missing target in an earlier trace. See [the renderer index](../renderer/README.md) and [the GP effect studies](../ring/README.md) for other examples of this distinction.

[Damage priorities](numbers.md) · [Findings](findings.tsv) · [Sources](sources.tsv)
