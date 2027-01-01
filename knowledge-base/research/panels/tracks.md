# Controller, target and program

A live animation controller has a retained list, a selected program and two pairs of list endpoints. `J12-21568` reserves a 48-byte slot after checking an enabled resource family. `J12-18868` resets it, then `J12-18869` resolves a program and prepares the target list before setting the time range.

`J12-18876` walks the program's [direct descriptors](directory.md). An auxiliary entry uses six words.

| Byte | Role |
| ---: | --- |
| 0 and 4 | Next and previous target |
| 8 and 12 | Resolved owner and node |
| 16 | Source descriptor |
| 20 | Current key position |

An unresolved node returns the entry to the pool. A short pool stops further reservations. Several tracks may use the same target. Keep the source descriptor distinct in each case. The controls provide up to seven requests with six auxiliary positions, compare the link order and test both missing keys separately. The [stock joins](matches.md) provide a separate full-population check.

`J12-18886` returns auxiliary links from both lists. `J12-18883` also releases the resource. `J12-21554` removes the instance from the active array, filling its former position from the last live entry. The returned handle can be the next one checked out. Do not use a remembered array index to identify a live controller.
