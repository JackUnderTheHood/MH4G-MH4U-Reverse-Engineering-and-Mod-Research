# Check entry capacity and sorting

## Keep byte counts separate from entry counts

J12-11706 resets the frame. J12-11675 takes the entry base and total, sets the used count to zero and sets two initial counters to `floor(total / 2)`. The scratch boundary is that many **eight-byte entries** after the initial base. With 63 total, the boundary is 248 bytes from the start. Recheck the active counters after the producer runs. A historical high-side user can change one of them.

J12-21257 uses a byte arena on the device. For the nonwrapping controls, when cursor is below limit, the returned address is base plus the old cursor. The output size is the smaller of request and remaining space. At or beyond the limit the pointer and output size are zero. A zero request with space can return a pointer while granting zero. J12-11669 requests whole 4096-byte units and publishes the **actual** end. A request of 4097 with just 4096 available gets a 4096-byte interval. Check available command bytes and entry capacity independently.

## Take the returned main base

J12-11680 sorts pairs of unsigned key and command pointer. A stage occupies the high five bits of the key. The secondary order and bias contribute to the low 27. The direct test checks counts zero through 23 and ten larger boundaries up to 255 against a stable reference sort. Equal keys preserve their original payload order. A high bit does not make a key negative.

For these cases the output alternates on successive merge passes. Counts zero and one keep the original pointer. For larger counts an odd `ceil(log2(count))` selects scratch. Thus two records move, three and four finish at the original base, and five through eight move. Recheck the pointer even if the input looked ordered.

J12-11666 first visits the auxiliary descriptors at context `+0x66EC`, counted by `+0x6AEC`. Each has a base at `+8` and count at `+0x0C`. A moved auxiliary result is copied back. The main result is handled differently. The function stores the pointer returned by the sort at context `+0x34` and returns the used count from `+0x38`. Keep the owner and current base together.

## How far this proof goes

The integrated control starts with [three characters](spans.md), supplies scale and ordinal information, and follows native binding, record assembly, span emission and final order. Twelve chains per region have contiguous spans, the expected descriptor and the expected stable order. The test uses a controlled font, textures, material and lookup tables. It does not show backend acceptance, hardware memory visibility or pixels. DPF045–DPF048, DPF060 and DPF070–DPF079 cover these limits. For the older publication experiments see [TF083–TF090](../renderer/findings.tsv).
