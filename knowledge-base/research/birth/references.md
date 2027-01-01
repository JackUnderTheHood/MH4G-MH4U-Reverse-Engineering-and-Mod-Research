# Reference replacement and last release

`J12-01525` is reached early in [activation](activation.md). Its R0 is a reference owner. It uses a provider at `+0xF0`, a pointer to a reference array at `+0xF4` and an unsigned count at `+0xF8`.

With a valid provider, release each old non-null slot through `J12-12433`. Pass the index through provider slot `+0x40` and call slot `+0x18` on the result. Install the returned reference. Check the three cache slots at `+0x18C`, release occupied ones and clear them. The check runs for each replacement. With a zero count or absent provider the original cache survives. Two references to the same object cause two decrements in the fixture.

## The last owner

The release helper reads the count at `+8` and tries to exchange it for one less using `J12-00473`. An unexpected old value supplies the next attempt. An old count of one enters the final decision. Compare the signed word at `+4` to the signed global threshold.

| Class with a threshold of 100 | Final call |
| --- | --- |
| -1, 99 | Virtual slot four on the object |
| 100, 101 | Queue service with the object in R1 |

The direct compare and exchange tests use twenty old and expected pairs. The endpoint tests intercept the two final calls. This establishes the route and the argument, with one emulated CPU and synthetic references. It does not test contention, memory ordering, queue completion or safe retirement on a graphics device. For later rendering work keep [the display studies](../display/README.md) separate.
