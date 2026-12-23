// Joins between the running system and device.c. The first word of the image is the OS "open program" hook.
    .option norelax
    .section .text.entry
    .globl _start, present_entry, touch_entry, maker_present, present_was, touch_was
_start:                             // a0 = program number, a1 = mode; replaces the first lines of esMODS_MOpen
    beqz a0, 9f
    li   a5, 0x40376d90
    slli t0, a0, 3
    add  a5, a5, t0
    ld   a5, 0(a5)
    ld   t1, 96(a5)
    addi sp, sp, -32
    sd   ra, 0(sp); sd a0, 8(sp); sd a1, 16(sp); sd t1, 24(sp)
    mv   a0, t1
    call on_open
    ld   ra, 0(sp); ld a0, 8(sp); ld a1, 16(sp); ld t1, 24(sp)
    addi sp, sp, 32
    jr   t1
9:  ret
present_entry:                      // seven arguments
    addi sp, sp, -80
    sd a0,0(sp); sd a1,8(sp); sd a2,16(sp); sd a3,24(sp); sd a4,32(sp); sd a5,40(sp); sd a6,48(sp); sd ra,56(sp); sd a7,64(sp)
    mv a0, sp
    call on_present
    mv t0, a0
    ld a0,0(sp); ld a1,8(sp); ld a2,16(sp); ld a3,24(sp); ld a4,32(sp); ld a5,40(sp); ld a6,48(sp); ld ra,56(sp); ld a7,64(sp)
    addi sp, sp, 80
    beqz t0, maker_present
    ret
maker_present:                      // the 8 bytes our hook replaced, then on into the maker's function
    .half 0x7155, 0xf152
    li s4, 0xe931dd50
    li t1, 0xe91a0d54
    jr t1
touch_entry:                        // (type, xs, ys)
    addi sp, sp, -32
    sd a0,0(sp); sd a1,8(sp); sd a2,16(sp); sd ra,24(sp)
    call on_touch
    mv t0, a0
    ld a0,0(sp); ld a1,8(sp); ld a2,16(sp); ld ra,24(sp)
    addi sp, sp, 32
    bnez t0, 8f
    li a5, 0xe93175b4
    li t1, 0xe918b092
    jr t1
8:  ret
    .section .rodata
    .balign 4
present_was: .half 0x7155, 0xf152, 0xda17, 0x17
touch_was:   .half 0xc797, 0x18, 0x8793, 0x52a7
