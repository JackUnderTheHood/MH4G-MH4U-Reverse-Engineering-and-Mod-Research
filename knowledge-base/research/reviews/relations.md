# Read the AI relation corrections in order

Eight historical tables contain 50 chain edges, 15,863 initial call labels, four narrower correction inventories and two resource inventories. The [table review](../../data-tables/review.tsv) gives the exact row counts and source identities for TRF020–027. The older and revised tables describe overlapping populations.

## From a call label to a native transfer

Every initial edge ID matches a [reviewed relation](../../data-tables/ai/relations-review-20261023-1.tsv) and an xref with the original owner, site and recorded destination. The source labels cover 905 structural containers. The October subset accounts for 533 affected labels in 217 of them. An ARM mnemonic can start with the letters BL and still describe a conditional branch without a link.

| Reviewed group | Independent result |
| --- | --- |
| 15,328 call labels | 15,326 destinations agree. For xrefs 402568 and 402582 the traced ARM destination is 0x0086678C. The earlier 0x0086678A is two bytes early. No old destination was silently rewritten. |
| 530 conditional branches | The non-linking transfer and target decode. The path survey reaches 527. The other three are 367696, 380951 and 415840. Decoding a word alone does not make the site executable from a trusted start. |
| Five unknowns | The sites for 303586, 303589, 367211 and 404709 have no traced path here. Site 342990 is in the other half of an instruction. Keep all five out of the call graph. |

Consult [path changes](../../functions/paths/changes.tsv), then use the indexed function to inspect reached edges. A static path is a way to navigate. It cannot tell how often the game took a branch.

```sh
python -B knowledge-base/query.py --xref 402568
python -B knowledge-base/query.py --id J12-15362 --links reached
```

## Decide whether a correction changes the claim

* The [46 reviewed chains](../../data-tables/ai/chain-edges-review-20261023.tsv) retain their claim text and grades. Edge 009 describes two calls made by the same caller. Edge 019 orders two stores in one helper. Edge 044 summarizes removal. Edge 046 summarizes a decision matrix. None gives the single direct call previously suggested by its label.
* The 50-row source has four additional IDs. Edge 047 follows a caller stack value into selector-indexed outputs. Edge 048 leaves a dependency on state +0x3E0 open. Edge 049 identifies three possible output pointers. Edge 050 limits the subsequent reads to a specific caller. Use [the target study](../monsters/target-selection.md) for IF058–062 and IF069.
* All 61 [field IDs](../../data-tables/ai/field-contracts.tsv) and their paired grades agree. One shortened displacement lost its selector. The target type byte is at state +0x278 **plus the selector**. Of the 61 rows, 26 require care when navigating dependencies. The impact inventory cannot independently verify field lifetime or meaning.
* All 68 [contract IDs](../../data-tables/ai/function-contracts.tsv) retain their indexed owners. Eighteen cards had callee-list changes and six others had count-only corrections. The old address 0x00908AAC is +0xCEC inside J12-15944. Use 0x00907DC0 as the candidate-output body entry. Starting at the old location omits earlier state and stack setup.

## Close only the matching resource questions

All four archived sample lengths and digests agree with their private identities. The three old requests concerned names, programs and a missing memory page. The [new member study](../programs/commands.md) supplies program boundaries, and [the file comparison](../programs/capture.md) identifies matching content for the truncated entry. The active selector and lost portion of that exact memory page remain unknown. See [the binding path](../programs/binding.md) before identifying an actor from an archive number.

[Findings](findings.tsv) · [Sources](sources.tsv) · [Monster research](../monsters/README.md)
