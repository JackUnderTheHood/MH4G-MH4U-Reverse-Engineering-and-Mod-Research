# Two recorded colors cannot determine the original lighting

The [historical comparison](../ring/materials.md) found that an authored RGB component of 255 became 253 and a component of 229 became 228. Both discrepancies were already present in the stored particle bases. One or two universal passes of multiplication by 255 and division by 256 fail that pair.

A second explanation can be tested directly with the [native distance path](fog.md) and [generator preparation](defaults.md). With start zero, end 250 and strength two, the following controls use a single distance for both words. The input channels are either all zero or all one.

| Distance | Input channel | Truncated addition | From 255 | From 229 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 255 | 229 |
| 1 | 0 | 0 | 253 | 228 |
| 2 | 0 | 0 | 252 | 227 |
| 2 | 1 | 1 | 253 | 228 |
| 3 | 1 | 2 | 253 | 228 |
| 20 | 1 | 19 | 253 | 229 |

The [three-image check](../../tools/lighting_probes.py) constructs another set of examples. For an additive byte `a`, keep the blend amount strictly inside both intervals that truncate to the requested pair. Choose a source channel that yields `a` after the two integer conversions. Run the actual directory, camera, distance, owner and generator entries. Additive values **zero through 17** all have working examples. They still match when the number of compact transforms is zero, one or three.

These are witnesses to ambiguity. They do not recover the historical input. To distinguish a stored override, distance adjustment or later refresh, compare the same owner, its distance terms and gates, the generator source and defaults before and after preparation, and the particle's initial and optional later base writes. The historical observation lacks that sequence. No compensating brightness constant follows from it.
