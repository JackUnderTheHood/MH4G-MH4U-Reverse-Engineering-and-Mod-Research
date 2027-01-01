# Layered Equipment in the v1.3.0 integration

The main appearance action now opens one **equipped-item grid**. Choose a worn weapon to browse the same weapon class. Choose worn armor to browse that slot. An empty slot or charm has no donor catalog. The outfit editor retains direct part selection.

- [Menu](merged_menu.py) keeps six visible rows and returns to the right operation after editing.
- [Material routing](relic.py) and [projection](projection.inc) select a local donor for supported weapon and armor light queries. An unrelated caller still sees the original item.
- [Bindings](bind.py) and [style restoration](style_binding.inc) connect the active character to the 120 hunter equipment sets and their five dye channels. There are still **40 independent layered outfits**.

Read the [research and limits](../../../knowledge-base/research/appearance/linked-sets.md) and [joint preparation procedure](../../../qol/storage/README.md). The full package reconstruction in this repository remains pinned to the earlier source. The component check cannot establish the displayed glow, the final color or successful save recovery on hardware.
