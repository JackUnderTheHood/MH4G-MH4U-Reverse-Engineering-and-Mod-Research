# How an effect finds ColorFog

The owner distance service first requests kind five. Its stock selector refers to the name `ColorFog` on all three programs. The [probe](../../tools/lighting_probes.py) uses that native string with a **synthetic** type code. Do not copy the fixture type number into a tool that reads live data.

1. Follow the directory at manager `+0x98`. Within it read the row count at `+0x50` and the pointer array at `+0x4C`.
2. A row pointer leads to a record whose first word points to an identity object. Match the requested type code against its descriptor chain. Match the name separately.
3. `J12-23201` returns the first matching index or all ones. `J12-23204` checks an unsigned index and returns a payload from row `+8`. The lookup can return zero on a missing directory, missing type or missing name.
4. The distance reference comes from the camera service. A pointer at `+0x1C` selects an object and its position at `+0x40`. A missing pointer uses a constant origin.

The test includes a match through the next type record, a wrong name with the right type, the right name with a wrong type and a request at the exact count. Treat these as runtime pointers. This lookup alone establishes no serialized file offsets, active map or captured camera.
