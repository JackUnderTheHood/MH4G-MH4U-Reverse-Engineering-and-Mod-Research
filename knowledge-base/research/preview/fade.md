# Check whether the overlay was actually cleared

The bar helper issues a black request with alpha 200. A clear normally sends transparent black and a different mode byte. If the separately referenced state has value one at `+0x175`, the clear returns before the packet is touched. This test includes values zero, one and two. A dark request still goes through in all three cases.

1. Read the cached pointer at camera manager `+0xE20`. First use requests 96 bytes with alignment 16, initializes a node, registers it and submits it to a group. Later calls reuse the packet.
2. The node registration has its own capacity rule. The previous count must be below half the stored limit. An initialized object can exist without this insertion.
3. Inspect both source colors, the four corner words, duration, elapsed time and mode. The first source is broadcast to all four corners. Positive duration starts in state one. Zero or negative starts in state four.

The [probe](../../tools/preview_probes.py) uses a controlled heap method and group submission, while the object initialization and corner copies execute natively. It checks both allocation and reuse, including an inhibited clear. There is no simulated out-of-memory recovery on this overlay path. The CPU packet does not establish visible opacity, the active screen, blending order or the absence of another overlay.
