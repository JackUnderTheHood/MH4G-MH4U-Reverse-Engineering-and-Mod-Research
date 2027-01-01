# How a monster gets a body, hitzones and HP

Begin with the [active definition and command binding](../programs/binding.md). In these notes **actor** means the monster object in R0 at J12-16182. **State** means the pointer at actor +0xE28. The setup runs with a missing command root in six controls per title. This isolates the body path without substituting any of the called routines.

## Keep three origins apart

Read unrelocated file positions from the member signature. A reference here is a little-endian member offset. The loaded definition payload starts at EMD +8. The loaded tuning payload starts at ETD +0x10. EMD +0xBC starts empty in the sampled files and holds a link after loading. Recheck the selected object before each use.

| Member offset | How it reaches the actor | First check |
| --- | --- | --- |
| EMD +0x08 | Copied to state +0x1B4 | Test individual bits at the consumer |
| EMD +0x20 | Primary list through J12-15960 to +0x574 | A nonzero object at +0x57C supplies its own pointer at +0x64 |
| EMD +0x24 | Second list through J12-16189 to +0x578 | Three missing, seven aliasing primary and 100 distinct per title |
| EMD +0x30 | J12-16204 copies the word to +0x420 | Check the event category before interpreting it |
| ETD +0x10 | Default maximum HP | Only mode one scales this input during J12-16432 |
| ETD +0x14 | Eight [part records](parts.md), ten bytes each | A selected override can change the secondary threshold |
| ETD +0x1C and +0x20 | Default and optional alternate [zone rows](physical.md), ten bytes each | Read the **current** pointer at state +0x460 + 4 × zone |

A primary record has a 44-byte stride. The first signed halfword of −1 ends the list. The [shape filter](../contacts/filtering.md) checks fields at +0x0A and +0x0C. **Use +6 for the zone and +8 for the part.** These two halfwords differ in 2,049 of 2,917 primary records per title. The second sections contain 1,604 stored rows. Seven primary aliases account for 117 duplicated rows, leaving 1,487 rows in distinct second lists. See [separation](separation.md) for a consumer that can prefer this list.

J12-16062 looks through the [selected tuning root](../scores/tuning.md) and initially binds eight pointers. J12-16139 changes one destination to any of eight alternate sources. When the alternate table is absent it keeps the old destination. J12-16200 restores the default for that index. All 64 index pairs are checked both ways. Of 110 effective tuning members per title, 65 have alternate rows. The ten bytes differ at 322 of 520 positions.

The family 001 method at table offset +0xC0 demonstrates a real switch. With the action halfword at actor +0x244 equal to zero, keys 5 and 6 consult the first count of part six. Below two they restore rows 0 through 6. From two upward they request the alternate bank. Row seven stays in place. The method test varies the key directly. It does not simulate a whole encounter.

## Check which HP ceiling is actually used

Start with the tune word, a 32-byte scaling row indexed by state +0x414 and the mode argument. In mode one the ordinary Japanese setup multiplies by the first float and truncates. In USA and EUR the routine can multiply that **truncated integer** again. For an unsigned current quest ID through 9,999, follow J12-13774 to the first relative target and read its signed byte at +0x22. Values 1–6 select 0.8, 7–11 select 0.9. The controlled values outside these bands leave the first product alone.

| Input fixed at 510 × 1.25 | JPN maximum | USA and EUR maximum | Numbered members per title |
| --- | ---: | ---: | ---: |
| Eligible lower band | 637 | 509 | 113 |
| Eligible higher band | 637 | 573 | 83 |
| Other | 637 | 637 | 312 |

The first product is 637.5. The Western helper writes 637, reads that integer back, multiplies by 0.8 in the lower band and truncates again to **509**. Applying both factors before truncating would predict 510. See [setup_probes.py](../../tools/setup_probes.py). The same maximum helper leaves the previous current HP untouched. The 508 cases use real quest identifiers and directory bytes with a **fixed test monster**. These numbers are unsuitable as a list of actual quest monster HP.

Family-specific code can update the ceiling again. In the family 045 example, one mask requests a newly scaled base of 20 and another doubles the result. Varying all 256 values also separates changes in size, reaction, collision flags and the request for an action. Only the request sink is substituted there. IMF001–046 include the exact calls and limits.

To check the [aggregates](../../formats/enemy-damage.json) locally, run `python -B knowledge-base/tools/enemy_damage.py`. Add `--titles TITLE_ROOT --config LOCAL_CONFIG` for the member loads, pointer checks and CPU controls. The test uses the three read-only installations and three pinned programs. Only derived counts go into this repository.
