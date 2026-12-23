// Runs inside the display's own start-up block once memory is set up and the OS is unpacked: instead of launching
// the OS it notes the clock settings, stores everything held in the cache, and returns to USB flash mode.
    .option norvc
    .globl _start
_start:
    li   s0, 0x43fff000
    li   t0, 0x02001510; lw t1, 0(t0); sw t1, 4(s0)      # AHB clock
    li   t0, 0x02001520; lw t1, 0(t0); sw t1, 8(s0)      # APB clock
    li   t0, 0x02001d00; lw t1, 0(t0); sw t1, 12(s0)     # CPU clock
    csrr t1, 0x7c0; sd t1, 16(s0)
    csrr t1, 0x7c1; sd t1, 24(s0)
    csrr t1, 0x7c2; sd t1, 32(s0)
    csrr t1, 0x7c5; sd t1, 40(s0)
    li   t1, 0x4e4f5445; sw t1, 0(s0)                    # "NOTE": written last
    csrci mstatus, 8
    csrw mie, zero
    .word 0x0030000b                                     # th.dcache.ciall: write back and empty the cache
    .word 0x0180000b                                     # th.sync
    csrw 0x7c1, zero                                     # caches off, as after power-on
    .word 0x0100000b                                     # th.icache.iall
    .word 0x01b0000b                                     # th.sync.is
    li   t2, 0x03000303; not t2, t2
    li   t0, 0x02001510; lw t1, 0(t0); and t1, t1, t2; sw t1, 0(t0); fence
    li   t0, 0x02001520; lw t1, 0(t0); and t1, t1, t2; sw t1, 0(t0); fence
    li   t0, 0x02001d00; li t1, 0x301; sw t1, 0(t0); fence
    li   t0, 0x02001a8c                                  # USB off for a moment, so the PC sees a fresh connection
    lw   t1, 0(t0); li t2, 0x10001; not t3, t2; and t1, t1, t3; sw t1, 0(t0); fence
    li   a0, 4000000; 1: addi a0, a0, -1; bnez a0, 1b
    lw   t1, 0(t0); li t2, 0x10000; or t1, t1, t2; sw t1, 0(t0); fence
    li   a0, 24000; 2: addi a0, a0, -1; bnez a0, 2b
    lw   t1, 0(t0); ori t1, t1, 1; sw t1, 0(t0); fence
    li   a0, 240000; 3: addi a0, a0, -1; bnez a0, 3b
    li   t0, 0x20; jr t0
