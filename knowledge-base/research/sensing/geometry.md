# Planar reach, angle wrap and the height exception

Active parameters `+0x14` point to 28-byte rows selected by the byte at state `+0x28C`. See `SNF040` through `SNF047` for the layout. A first word of minus one selects the monster position lifted by 50 and the two cached turns. Otherwise use the remapped transform. Hunter and companion endpoints in the ordinary tests have 100 added to Y.

For a transform, use the low selector byte as an index through owner `+0x228`. A remapped byte of 255 returns null. Otherwise take the row at the bank from `+0x224` with stride 168 and copy 64 bytes from row plus eight. The copy wrapper retries slot zero on a miss and assumes a valid result. The strict fixture places translation at transform plus 48.

## Test J12-16500 in isolation

The origin is R3 and the first stack argument is the destination. S0 supplies the planar limit. The remaining stack values are the pitch and yaw references. The two angular differences wrap at 65536. Compare the shorter distance, including equality, against the corresponding unsigned halfwidth.

1. Reject a horizontal distance over the limit. A three, four, five triangle tests equality without rounding.
2. Test the yaw difference. Failure prevents the pitch call.
3. Height lies inside the inclusive interval from source Y minus the lower tolerance to source Y plus the upper tolerance.
4. In ordinary mode an inside height succeeds immediately. Outside the interval, a passing pitch can rescue it. In strict mode an outside height fails immediately and an inside height still needs a passing pitch.

Pitch uses the negative Y difference and the planar length. Yaw uses the X and Z differences. The direction service is intercepted to vary the returned angle independently. The ordinary row uses halfwidths at `+0x14` and `+0x16`. Before the location scan, the local copy substitutes the pair at `+0x18`. The stored row is unchanged.
