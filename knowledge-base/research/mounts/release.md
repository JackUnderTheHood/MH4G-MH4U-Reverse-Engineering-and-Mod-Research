# Replaying the private GP mount in version 1.2.8

The [release exercise](../../tools/gp_package.py) accepts the six [pinned ZIPs](../../regional/packages-128.tsv) and the three local programs. It reads one weapon archive per package in memory. It never rewrites the files. Run `python -B knowledge-base/tools/gp_package.py --config LOCAL --packages` followed by all six package paths.

## Evidence boundary

The [GP implementation](../../../weapons/charge-blade/shared/src/gp_circular_effect.cpp), [argument definitions](../../../weapons/charge-blade/shared/include/gp_native_abi_v048.hpp) and [owner checks](../../../weapons/charge-blade/shared/include/gp_native_transaction_v068.hpp) provide the call order. The test follows those native calls with synthetic service handles, group arrays, a parent transform and initial effect states. It runs the stock reader, class constructors, model generator initializer, transform builder, member work and cleanup. It checks the relevant state before invoking activation. It does not run the whole plugin handler, a real cache manager, hardware or a GPU.

## Resolve a typed key

The weapon archive has 405 members. In zero-based order the five-row EFL occupies 228. The direct model requests resolve at 226, 221, 222, 223 and 222. The fourth row also requests the animation at 227. Names alone would pick up other classes. There are four distinct model keys and one animation key. The EFL body matches across the six packages. Whole archives can differ.

## Follow the native sequence

Register the fresh composite in group 20. Confirm the first and last pointers, membership mask 16, the added slot and the active count. Pass include mask 1 and an all-ones category mask to J12-19151 with the root joint sentinel and order 4. The [mount](root.md) precedes virtual +0x6C. Check the setup result before using J12-22244 with argument one. In the successful fixture the owner has 0x40000 set and 0x4000 clear, and all four members have bit seven set.

| Source row | Model ordinal | Source transform | Compact ID | Reserved bytes |
| --- | ---: | ---: | ---: | ---: |
| 0 | 226 | 3 | 0 | 400 |
| 1 | 221 | 2 | 1 | 432 |
| 2 | 222 | 0 | 2 | 432 |
| 3 | 223 | 1 | 3 | 432 |
| 4 | 222 | 2 | 1 | 400 |

The list declares nine transforms. Rows 1 and 4 share a transform. Rows 2 and 4 share a model. These are different relationships. Four compact members account for 1,216 bytes. Adding 2,096 bytes of reservations gives 3,312 bytes. This total excludes the owner, the five objects and separate resource allocations.

## Nine controls per package

* Include mask 1 and the all-ones mask both instantiate the five generators. Mask 2 allows only row 1. That case uses 736 bytes and fails the four-record requirement. Mask zero selects no row.
* Delay one of four distinct model keys until after the EFL. Affected rows get status 16. Delaying the shared model marks rows 2 and 4. Setup stops at the first failed initialization.
* Delay only the animation. Row 3 gets status 8. Four linked nodes return to the pool. The group still contains the outer owner. This reproduces the mechanism of the [historical order failure](../ring/resources.md). The actual version 1.2.8 order passes.

All 54 outcomes agree across profiles. This is a CPU and dependency check. See the [presentation record](../ring/presentation.md) for the separate brightness and display evidence.
