OUTPUT_ARCH(riscv)
SECTIONS{ . = 0x43200000; .text : { *(.text.entry) *(.text*) } .rodata : { *(.rodata* .srodata*) } .data : ALIGN(16) { *(.data* .sdata*) } .bss : ALIGN(16) { *(.bss* .sbss* COMMON) } /DISCARD/ : { *(.comment) *(.riscv.attributes) } }
