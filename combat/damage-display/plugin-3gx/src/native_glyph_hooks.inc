// These two normal game paths also execute when Damage Display is idle. Only
// a possible match needs a full ReplayFrame. Preserve flags, SP and both
// scratch registers and run the original instruction on either branch.
#define GLYPH_GATE(name, number, policy, mismatch, continuation) \
    FRAME_REPLAY_INTEGER(name##Tracked, number, policy) \
    extern "C" __attribute__((naked,used)) void name() { \
        asm volatile("push {r0,r1}\n" \
                     "mrs r0,cpsr\n" \
                     "ldr r1,2f\n" \
                     "1: add r1,pc,r1\n" \
                     "ldr r1,[r1]\n" \
                     "cmp r1,#0\nbeq 3f\n" mismatch \
                     "msr cpsr_fs,r0\npop {r0,r1}\nb " #name "Tracked\n" \
                     "3: msr cpsr_fs,r0\npop {r0,r1}\nb " #continuation "\n" \
                     ".align 2\n2: .word NativeGlyphWanted - (1b + 8)\n"); \
    }
#define GLYPH_GEOMETRY_GATE(name, number, policy) \
    GLYPH_GATE(name,number,policy,"cmp r1,r5\nbne 3f\n",RetireContinueGlyphGeometry)
#define GLYPH_TRANSFER_GATE(name, number, policy) \
    GLYPH_GATE(name,number,policy,"",RetireContinueGlyphTransfer)
RETIRE_HOOK_IMPL(GlyphGeometry, 20, "ldr r1, [r5]", 0xbe0b2c, GLYPH_GEOMETRY_GATE)
RETIRE_HOOK_IMPL(GlyphTransfer, 21, "add r0, r6, #0xc00", 0xbe10b8, GLYPH_TRANSFER_GATE)
#undef GLYPH_TRANSFER_GATE
#undef GLYPH_GEOMETRY_GATE
#undef GLYPH_GATE
