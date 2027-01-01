# Hold, resume and consume sound commands

`AQF009` owns the outer wait loop. R0 points to a control object with a stop byte at `+0x14`. The test sets it before the first pass or at the second service boundary after one, two or three passes. The service gate can reject the inner pass independently. Only an admitted pass takes the guest tick and reaches the stock command drain. The fixture intercepts only the expected tick query at three checked guest sites. No operating system service is called.

The primary voice pool starts at manager `+0x18`, the secondary at `+0x5B98`. Strides are 976 and 936. The counts are at `+0x9008` and `+0x900C`. Treat the pools as different layouts even though both have a reason word at voice `+0xA4`.

| Input | Hold mask | Clearing rule |
| --- | --- | --- |
| Manager `+0x9344` | `0x04` | Clear when the corresponding input is zero |
| Manager `+0x9345` | `0x08` | Clear when the corresponding input is zero |

`AQF010` can add a reason without deleting another. `AQF011` checks the remaining word. Even an unrelated low bit prevents the resume request. In the second pool a return to state one clears `+0x244`.

At the voice level the one-to-two transition sends mode two to the tested live handles. The return sends mode zero and refreshes the output blocks. With controlled readings of 75 and 88 the old reference 999 becomes 1012. Those values check arithmetic. They give no measured pause duration, timing guarantee or audio latency.
