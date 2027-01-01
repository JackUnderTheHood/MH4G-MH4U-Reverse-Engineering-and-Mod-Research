OUTPUT_ARCH(arm)
ENTRY(hud_private_pool_init)
SECTIONS {
 .text 0x02014000 : { *(.text) *(.text.*) }
 .unexpected : { *(.data*) *(.bss*) *(COMMON) }
 /DISCARD/ : { *(.ARM.attributes) *(.comment) *(.note*) }
}
ASSERT(SIZEOF(.text) <= 0x8000, "local R3 HUD helper reservation exceeded")
ASSERT(SIZEOF(.unexpected) == 0, "HUD helper writable data must be separately owned")
