# Which count survives a clear

Three words sit next to each other in the node state. Their values can diverge.

| Offset | During a request | After a clear |
| --- | --- | --- |
| +0x6C | Logical length | Can retain its earlier value |
| +0x70 | Current child capacity | Zero |
| +0x74 | Requested capacity | Zero |

Two units and copy mask five request six children. Shrinking to one unit releases three pairs from the end. A zero count or a leading zero halfword clears the chain. The tests cover every copy mask and every size transition from zero through six, including equal sizes. The combined update result uses its low bit for the direct dirty path. A controlled result of two instead marks or queues a notification.

Each allocation takes a descriptor and a separate leaf. `J12-18903` handles the first new child. `J12-18899` can initialize later children inline. Both paths read the [same global scale](defaults.md). The return service repairs links in either direction. If a companion is pending, it also removes that record. Low types zero through four select data pools with pointer-table indices 1, 3, 4, 5 and 2 respectively. A type-five control returns its descriptor without selecting a data pool.

Successful initializations require working pool capacity. A pool returning no item does not establish a safe failure response by its caller.
