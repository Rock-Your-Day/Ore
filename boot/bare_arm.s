// Start of bootable ARM64 images and the instructions Ore has no words for.
// tools/gen_boot.py turns this file into compiler/08_bare.ore.
start: mov x19, x0
adr x20, info
mov x21, #0
ldr x2, [x20, #96]                  // first table: 1 GB of devices, then 3 GB of memory, mapped to itself
mov x3, #0x401
movk x3, #0x0060, lsl #48
str x3, [x2]
mov x3, #0x40000000
movk x3, #0x0705
mov x4, #0x40000000
str x3, [x2, #8]
add x3, x3, x4
str x3, [x2, #16]
add x3, x3, x4
str x3, [x2, #24]
b setup
second: mov x19, x0                 // another core: x0 = address of its stack and function
adr x20, info
mov x21, #1
ldr x2, [x20, #40]
setup: mov x0, #0x300000
msr cpacr_el1, x0                   // vector registers
mov x0, #0xFF00
msr mair_el1, x0                    // type 0 devices, type 1 memory with caches
mov x0, #0x3519
movk x0, #0x8080, lsl #16
movk x0, #0x2, lsl #32
msr tcr_el1, x0                     // addresses of 39 bits, 4 KB pages
msr ttbr0_el1, x2
dsb sy
tlbi vmalle1
dsb sy
isb
mrs x0, sctlr_el1
mov x1, #0x1005
orr x0, x0, x1                      // translation and caches
mov x1, #2
bic x0, x0, x1                      // unaligned addresses are allowed
msr sctlr_el1, x0
isb
ldr x0, [x20, #72]
msr vbar_el1, x0
ldr x0, [x20, #48]
msr spsel, #1
mov sp, x0                          // stack for faults
msr spsel, #0
isb
cbnz x21, 1f
ldr x1, [x20, #104]
mov sp, x1
mov x0, x19
ldr x16, [x20, #112]
blr x16                             // rt_start(boot information)
stop: wfi
b stop
1: ldp x1, x2, [x19]
mov sp, x1
blr x2
b stop
// ---- syscall(k, a, b, c) on bare machines; all registers but x15 are kept ----
machine: sub sp, sp, #64
stp x0, x1, [sp]
stp x2, x3, [sp, #16]
stp x4, x5, [sp, #32]
stp x8, x30, [sp, #48]
ldp x0, x1, [sp, #64]
ldp x2, x3, [sp, #80]
tbz x0, #31, 1f
hvc #0                              // a function of the hypervisor ("PSCI")
b 9f
1: mov x4, x0
adr x0, info                        // 0: address of the table at the end
cbz x4, 9f
subs x4, x4, #1
b.ne 2f
isb                                 // 1: time in ticks
mrs x0, cntvct_el0
b 9f
2: subs x4, x4, #1
b.ne 3f
wfe                                 // 2: wait for an event
b 9f
3: subs x4, x4, #1
b.ne 4f
mrs x0, cntfrq_el0                  // 3: ticks per second
b 9f
4: subs x4, x4, #1
b.ne 5f
dsb sy                              // 4: send an event to all cores
sev
b 9f
5: subs x4, x4, #1
b.ne 6f
dsb sy                              // 5: use page table a. Translation is off while the tables change.
mrs x2, sctlr_el1
bic x3, x2, #1
msr sctlr_el1, x3
isb
msr ttbr0_el1, x1
tlbi vmalle1
dsb sy
isb
msr sctlr_el1, x2
isb
b 9f
6: subs x4, x4, #1
b.ne 7f
msr cntkctl_el1, x1                 // 6: how often an event comes by itself
isb
b 9f
7: subs x4, x4, #1
b.ne 8f
mov x4, #100                        // 7: random number, or 0
10: mrs x0, s3_3_c2_c4_0
b.ne 9f
subs x4, x4, #1
b.ne 10b
mov x0, #0
b 9f
8: subs x4, x4, #1
b.ne 11f
mrs x0, far_el1                     // 8: address of the last fault
b 9f
11: subs x4, x4, #1
b.ne 12f
mrs x0, elr_el1                     // 9: where it happened
b 9f
12: subs x4, x4, #1
b.ne 13f
mrs x0, id_aa64isar0_el1            // 10: what the processor can do
b 9f
13: subs x4, x4, #1
b.ne 14f
dsb sy                              // 11: everything written is visible to devices
b 9f
14: subs x4, x4, #1
b.ne 16f
cbz x1, 15f                         // 12: sleep until an interrupt comes or a ticks have passed (0: any number)
msr cntv_tval_el0, x1
mov x2, #1
msr cntv_ctl_el0, x2
isb
15: dsb sy
wfi
msr cntv_ctl_el0, xzr
isb
b 9f
16: subs x4, x4, #1
b.ne 17f
mrs x2, s3_0_c12_c12_5              // 13: this core takes interrupts from a controller of version 3
orr x2, x2, #1
msr s3_0_c12_c12_5, x2
isb
mov x2, #255
msr s3_0_c4_c6_0, x2
mov x2, #1
msr s3_0_c12_c12_7, x2
isb
b 9f
17: subs x4, x4, #1
b.ne 18f
dsb sy                              // 14: interrupt 0 to all other cores, version 3
mov x2, #0x10000000000
msr s3_0_c12_c11_5, x2
isb
b 9f
18: subs x4, x4, #1
b.ne 19f
mrs x0, s3_0_c12_c12_0              // 15: take the waiting interrupt and end it, version 3
dsb sy
and x2, x0, #0xffffff
cmp x2, #1020
b.hs 9f
msr s3_0_c12_c12_1, x0
isb
b 9f
19: mrs x0, mpidr_el1               // 16: number of this core
9: mov x15, x0
ldp x0, x1, [sp]
ldp x2, x3, [sp, #16]
ldp x4, x5, [sp, #32]
ldp x8, x30, [sp, #48]
add sp, sp, #64
ret
// ---- faults: x0 = number of the vector. The first core that comes here reports it. ----
fault: adr x20, info
ldr x1, [x20, #120]
2: ldaxr w2, [x1]
cbnz w2, stop
mov w2, #1
stlxr w3, w2, [x1]
cbnz w3, 2b
mov x1, #0x0A000000
add x0, x0, x1
mrs x1, esr_el1
sub sp, sp, #64
ldr x16, [x20, #128]
blr x16                             // rt_trap(10 << 24 | number, reason)
b stop
.balign 8
info:
