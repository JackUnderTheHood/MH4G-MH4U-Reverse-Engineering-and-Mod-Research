# A shared catalog picker, relic glow and linked sets

## One entry for worn gear

The v1.3.0 [picker](../../../equipment/layered-equipment/linked-sets/merged_menu.py) opens one grid. A worn weapon selects its weapon class. Worn armor selects the corresponding armor slot. An empty slot or charm cannot open a donor list. The separate outfit editor keeps its direct part selector.

The six rows start with the grid, then the three outfit operations, pigment and hunter editing. Returning from the editor or canceling a choice must restore the shifted row. The historical seven-row layout still belongs to the previous integration.

## Why a relic look can remain dark

A model replacement and a material decision are separate steps. A normal base item can lack the light flag of a relic donor. The [material projection](../../../equipment/layered-equipment/linked-sets/projection.inc) checks the local avatar, parameter pointer, part, original identity and active compatible donor. It returns 0 or 1 for a recognized visual decision and 2 for normal processing. The disposable preview copy can receive the light bit. Original inventory rows stay unchanged.

The [regional check](../../../equipment/layered-equipment/linked-sets/relic.py) checks four weapon and nine armor query sites against the gate and keeps three inventory callers as controls. Three weapon prechecks can also intercept a decision before the gate. These counts describe callers and four hook sites. They do not measure rendered brightness.

## Two collections

The 40 independently saved outfits retain their numbering. The [120 hunter equipment sets](../qol/10-equipment-sets.md) have their own linked looks and five dye channels. The first 40 use the original cache and the remaining 80 use the extended bank. [Recall and set operations](../../../equipment/layered-equipment/linked-sets/bind.py) follow the selected row. The [restore path](../../../equipment/layered-equipment/linked-sets/style_binding.inc) checks the current character and remaps the five armor donors after a sex change.

Evidence · AS047–AS051. The [source procedure](../../../qol/storage/README.md) separates this component review from the earlier reproducible packages. A successful lookup cannot establish whether the final image, colors or preview were correct.
