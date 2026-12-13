/* SPDX-License-Identifier: MIT */
ENTRY(boot_reset)
MEMORY {
    FLASH (rx) : ORIGIN = 0, LENGTH = 32K
    RAM (rwx) : ORIGIN = 0x20020000, LENGTH = 64K
}
_stack_top = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
    .start : { KEEP(*(.vectors)) *(.start) } > FLASH
    .ram : {
        _code = .;
        *(.text*) *(.rodata*) *(.data*)
        . = ALIGN(4);
        _code_end = .;
    } > RAM AT> FLASH
    _load = LOADADDR(.ram);
    .bss (NOLOAD) : {
        _bss = .;
        *(.bss*) *(COMMON)
        . = ALIGN(8);
        _end = .;
    } > RAM
    ASSERT(_end < _stack_top - 12288, "Boot stack too small")
    /DISCARD/ : { *(.ARM.exidx*) }
}
