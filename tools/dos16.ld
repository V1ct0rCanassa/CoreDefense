SECTIONS { . = 0x100; .text : { *(.text) } .data ALIGN(4) : { *(.data) } .bss ALIGN(4) (NOLOAD) : { *(.bss) } /DISCARD/ : { *(.note*) *(.comment*) } }
