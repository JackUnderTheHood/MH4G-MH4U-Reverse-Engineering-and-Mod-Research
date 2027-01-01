# Checking a type through the final object table

A descriptor and an instance lead to different tables. Starting from the [descriptor](../type_catalog/descriptor.md), table +0x08 requests an object. Starting from the completed instance, table +0x14 leads back to the descriptor for the observed systems and resources.

For example, the Japanese `sQuest` method at `0x00CE31D4` accepts a controlled allocation result. The completed object points to `0x00E45468`. Its cell at `0x00E4547C` leads to `0x00CE3220`, which returns `0x010945B0`. This is the same descriptor that was supplied to the factory. A temporary base table near the beginning of construction cannot establish that result.

## Reading the accessor table

The [accessor rows](../../objects/type-accessors.tsv) keep one read-only pointer cell per line. In the three programs 3,241 such cells refer to 2,932 distinct regional methods. To count methods, group by region and target. To count labels, group by class name.

| Observation | Cells | Scope |
| --- | ---: | --- |
| `resource` | 269 | Table observed after a [resource creation](../file-types/dispatch.md) |
| `system` | 103 | Table verified after a [system return](factory.md) |
| `pointer` | 2,869 | Read-only reference with a verified target. Its owning table is open. |

The recognizer follows aligned pointers, checks a constant-return form in ARM code and runs each method using three receiver values. It verifies the result, preserved registers, stack, return address and absence of writes. All accepted methods return a known registered descriptor in two instructions. This particular form ignores its receiver, so even a correct result cannot prove that an arbitrary pointer is a valid instance.

Ten Japanese labels and eleven labels in each Western image had no match in this survey. Other forms and indirect returns are possible. Twelve Japanese entries share three descriptor identities. See [extra starts](peers.md) for how they are handled.
