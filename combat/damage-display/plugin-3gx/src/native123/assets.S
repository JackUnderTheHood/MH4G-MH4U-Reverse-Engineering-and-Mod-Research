.section .rodata
.balign 4096
.global NativeDigitAtlas
NativeDigitAtlas:
.incbin "source/native123/atlas.bin"
.balign 16
.global NativeDigitMesh
NativeDigitMesh:
.incbin "source/native123/mesh.bin"
