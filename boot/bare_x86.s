# Start of bootable x86-64 images and the instructions Ore has no words for.
# tools/gen_boot.py turns this file into compiler/08_bare.ore.
.intel_syntax noprefix
# ---- 32-bit start ("PVH", QEMU and newer Firecracker): ebx = boot information ----
.code32
start32:
mov esi, ebx
mov edi, [info + 96]                # first tables: 6 zeroed pages that map 4 GB to itself
lea eax, [edi + 0x1003]
mov [edi], eax
lea eax, [edi + 0x2003]
xor ecx, ecx
1: mov [edi + ecx * 8 + 0x1000], eax
add eax, 0x1000
inc ecx
cmp ecx, 4
jne 1b
mov eax, 0x83                       # pages of 2 MB
xor ecx, ecx
2: mov [edi + ecx * 8 + 0x2000], eax
add eax, 0x200000
inc ecx
cmp ecx, 2048
jne 2b
mov cr3, edi
mov eax, cr4
or eax, 0x20                        # physical address extension
mov cr4, eax
mov ecx, 0xC0000080                 # EFER
rdmsr
or eax, 0x100                       # long mode
wrmsr
mov eax, cr0
or eax, 0x80000001                  # paging, protection
mov cr0, eax
lgdt [gdtr]
ljmp 8, offset start64
# ---- 64-bit start (Linux boot protocol, Firecracker): rsi = boot information ----
.code64
start64:
xor ebp, ebp
setup: cli                          # interrupts are taken only while waiting, see call 2
cld
xor eax, eax                        # the loader's segments mean nothing in our table
mov ds, ax
mov es, ax
mov ss, ax
mov rax, cr4
or eax, 0x40600                     # SSE, its exceptions, XSAVE
mov cr4, rax
mov rax, cr0
and eax, 0xFFFFFFF3                 # no emulation
or eax, 2
mov cr0, rax
xor ecx, ecx
xor edx, edx
mov eax, [rip + info + 88]          # vector registers to switch on
xsetbv
test ebp, ebp
jnz 1f
mov rsp, [rip + info + 104]
mov rcx, rsi
call [rip + info + 112]             # rt_start(boot information)
jmp stop
# another core: rsi = number of cores so far, stacks, bytes of each, most cores, function
1: mov eax, 1
lock xadd [rsi], rax
cmp rax, [rsi + 24]
jae stop
inc rax
imul rax, [rsi + 16]
add rax, [rsi + 8]
lea rsp, [rax - 64]
call [rsi + 32]
stop: cli
hlt
jmp stop
second: mov rsi, [LOW_DATA]
mov ebp, 1
jmp setup
# ---- syscall(k, a, b, c) on bare machines; all registers but rax are kept ----
machine: push rbx
push rcx
push rdx
push rsi
push rdi
mov edi, [rsp + 48]
mov rsi, [rsp + 56]
mov rcx, [rsp + 64]
lea rax, [rip + info]               # 0: address of the table at the end
dec edi
js 9f
jz 1f
dec edi
jz 2f
dec edi
jz 3f
dec edi
jz 4f
dec edi
jz 5f
dec edi
jz 6f
dec edi
jz 7f
dec edi
jz 8f
mov eax, esi                        # 9: cpuid(a), register b of eax ebx ecx edx
mov edi, ecx
xor ecx, ecx
cpuid
dec edi
js 10f
jz 11f
dec edi
cmovz eax, ecx
cmovnz eax, edx
jmp 10f
11: mov eax, ebx
10: mov eax, eax
jmp 9f
1: lfence                           # 1: time stamp
rdtsc
shl rdx, 32
or rax, rdx
jmp 9f
2: sti                              # 2: wait for an interrupt; one that came before ends the wait too
hlt
cli
jmp 9f
3: mov ecx, esi                     # 3: read model-specific register a
rdmsr
shl rdx, 32
or rax, rdx
jmp 9f
4: mov rax, rcx                     # 4: write b to it
mov rdx, rcx
shr rdx, 32
mov ecx, esi
wrmsr
jmp 9f
5: mov rax, cr0                     # 5: use page tables a; read-only pages hold for us too
or eax, 0x10000
mov cr0, rax
mov cr3, rsi
jmp 9f
6: lgdt [rsi]                       # 6: use descriptor tables at a and a + 16, task b
lidt [rsi + 16]
ltr cx
jmp 9f
7: mov ecx, 100                     # 7: random number, or 0
12: rdrand rax
jc 9f
loop 12b
xor eax, eax
jmp 9f
8: mov rax, cr2                     # 8: address of the last page fault
9: pop rdi
pop rsi
pop rdx
pop rcx
pop rbx
ret
# ---- faults: the number of the exception was pushed. The first core that comes here reports it. ----
fault: mov rax, [rip + info + 120]
lock bts dword ptr [rax], 0
jc stop
pop rcx
mov rdx, rsp
and rsp, -64
sub rsp, 64
add rcx, 0x0A000000
call [rip + info + 128]             # rt_trap(10 << 24 | number, address of what the processor pushed)
jmp stop
# ---- every other interrupt only ends the wait ----
wake: push rax
mov eax, 0xFEE000B0
mov dword ptr [rax], 0
pop rax
iretq
# ---- other cores start here in 16-bit mode, copied to address 0x8000 ----
.code16
low: cli
xor ax, ax
mov ds, ax
lgdt [LOW_GDTR]
mov eax, [LOW_TABLES]
mov cr3, eax
mov eax, 0x40620
mov cr4, eax
mov ecx, 0xC0000080
mov eax, 0x900                      # long mode, no execution of data
xor edx, edx
wrmsr
mov eax, 0x80010033                 # paging, protection, caches, read-only pages hold
mov cr0, eax
.att_syntax prefix
ljmpl $8, $second
.intel_syntax noprefix
.code64
.balign 8
gdt: .quad 0
.quad 0x00AF9B000000FFFF            # 64-bit code
low_gdtr: .word 15
.long 0x8000 + gdt - low
.balign 8
low_end:                            # after the copy: address of what core setup needs, page tables
.set LOW_DATA, 0x8000 + low_end - low
.set LOW_TABLES, LOW_DATA + 8
.set LOW_GDTR, 0x8000 + low_gdtr - low
gdtr: .word 15
.long gdt
.balign 8
info:
