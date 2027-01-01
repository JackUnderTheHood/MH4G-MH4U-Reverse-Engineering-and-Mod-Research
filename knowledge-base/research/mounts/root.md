# How a mounted effect chooses its root

There are two paths to compare. A [normal packet](../owners/requests.md) can initialize the list before attaching the owner. The private GP path registers first and uses J12-19151 to mount before initialization. Using the packet order to debug this GP route would miss a real dependency.

## Arguments

| Location at entry | J12-19151 |
| --- | --- |
| R0, R1 | Concrete owner and EFL |
| R2, R3 | Include and category masks |
| First two stack words | Quaternion pointer and parent pointer |
| Third stack word | Signed logical joint index |
| Fourth and fifth words | Offset pointer and rotation order |

The mount helper J12-02670 accepts the owner, quaternion pointer, parent and joint in registers and the remaining pair on the stack. It writes the offset at owner +0x160. A negative joint selects the root matrix at parent +0xB0 on the active path. A nonnegative key can call the parent through +0x54. The joint service in the [probe](../../tools/mount_probes.py) returns an identity matrix.

## Distinguish position and orientation

The fixture uses a quarter turn, a translation of (3, 5, 9), local offset (1.25, 2.5, −9), an identity quaternion and a preexisting position of (21, 17, 59). With an active parent and negative joint, the high nibble of +0x114 makes these results distinguishable.

| Mode | Stored position | Tested basis |
| --- | --- | --- |
| 0 or 1 | (0.5, 6.25, 0) | Parent quarter turn |
| 2 | (0.5, 6.25, 0) | Supplied identity |
| 3 | (21, 17, 59) | Supplied identity |

An inactive parent uses the supplied offset directly. Mode 3 with an active parent also bypasses the joint service for the tested nonnegative keys. J12-19151 writes a separate value six in bits 24 through 27 **after** the virtual setup call. These two nibbles have different meanings.

The test covers 60 attachment combinations and 36 empty-list mount controls per region. Use the [historical orientation evidence](../ring/orientation.md) to decide which live mode, phase and matrix are relevant. These checks establish CPU placement for the supplied matrices.
