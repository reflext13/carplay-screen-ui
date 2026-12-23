// Puts back the clocks noted by handback.S, repeats the start-up block's cache settings and starts the OS in memory.
    .option norvc
    .globl _start
_start:
    li   s0, 0x43fff000
    lw   t1, 0(s0); li t2, 0x4e4f5445; bne t1, t2, 9f    # no notes: return to flash mode
    csrci mstatus, 8
    csrw mie, zero
    .word 0x0030000b                                     # th.dcache.ciall, th.sync: keep anything still in the cache
    .word 0x0180000b
    li   t0, 0x02001510; lw t1, 4(s0); sw t1, 0(t0); fence
    li   t0, 0x02001520; lw t1, 8(s0); sw t1, 0(t0); fence
    li   t0, 0x02001d00; lw t1, 12(s0); sw t1, 0(t0); fence
    li   a0, 24000; 1: addi a0, a0, -1; bnez a0, 1b
    li   t1, 0x70013; csrw 0x7c2, t1
    li   t1, 0x11fb; csrw 0x7c1, t1
    li   t1, 0x638000; csrs 0x7c0, t1
    li   t1, 0x16e30c; csrw 0x7c5, t1
    .word 0x0100000b
    .word 0x01b0000b
    .word 0x0000100f                                     # fence.i
    li   a0, 0x40000000; mv a1, zero; mv a2, zero; jr a0
9:  ret
