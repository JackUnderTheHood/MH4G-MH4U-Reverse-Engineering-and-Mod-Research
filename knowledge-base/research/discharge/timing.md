# Reading the motion threshold helper

`J12-19309` passes the selector to `J12-19234`. The selector, active layer and time direction all matter. In the ordinary forward controls below, `a` is the previous position, `b` the evaluated upper position, `t` the first threshold and `u` the second. Equality at either endpoint distinguishes neighboring modes.

| Selector | Admission for an ordinary forward step |
| ---: | --- |
| 0 | `a < t <= b` |
| 1, 6 | `b >= t` |
| 2 | `b < t` |
| 3, 7 | `t <= b <= u` |
| 4 | `t < b <= u` |
| 5 | `t <= b < u` |
| 8 | `a < t`. A writable result can receive the crossing fraction when `b > t`. |
| 9 | At least one endpoint in `[t,u]` |
| 10 | The step intersects `[t,u]`, including a jump over both thresholds |
| 11 | At least one endpoint in `(t,u]` |
| 12 | At least one endpoint in `[t,u)` |

A whole step from 2 to 10 with the window 3 through 9 separates 9 and 10. Neither endpoint is in the window. Only 10 sees the interior crossing. `J12-19241` divides the positive overlap by the positive length of the step. It returns zero for empty or reversed steps. The percentage can be zero at an accepted endpoint.

The ordinary mode-zero path reads the previous position and a separate advance. `6.9996` can round up to seven, while `6.9994` does not. The [motion study](../motion/README.md) documents which stored cursor is current. A delay can prevent the normal test or make the calculation use the updated cursor and the remaining part of a step. The delay selection bit and the alternate layer are separate controls.

At a loop endpoint of 10 and previous position 9, compare a zero loop start with a positive start of two. The first clamps at the endpoint. The second takes a split test, with a high part above the previous time and a low part beginning at two. Even a threshold of eleven can pass the high test in that synthetic state. Keep the caller's valid range separate from the helper's Boolean result.
