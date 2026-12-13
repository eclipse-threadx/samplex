/* SPDX-License-Identifier: MIT */
ENTRY(Reset_Handler)
MEMORY { RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 192K }
_stack_top = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
    .vectors (DEFINED(SIGNED_APP) ? 0x20000400 : 0x20000000) : { KEEP(*(.vectors)) } > RAM
    .text : { *(.text*) *(.rodata*) } > RAM
    .ARM.exidx : { *(.ARM.exidx*) } > RAM
    .data : { *(.data*) } > RAM
    .bss (NOLOAD) : {
        . = ALIGN(8);
        _bss = .;
        *(.bss*) *(COMMON)
        . = ALIGN(8);
        _end = .;
    } > RAM
    ASSERT(!DEFINED(SIGNED_APP) || _end <= 0x2001e000, "App exceeds boot load window")
    ASSERT(_end <= _stack_top - 8192, "Insufficient interrupt stack")
}
