; stage2 - compiler for Ore0, the subset of Ore that the full compiler is written in.
; Input for boot/stage1. stdin: Ore0 source, stdout: a static x86-64 Linux executable.
;
; Ore0: const, global (i64, [i64: N], [u8: N] with optional string), fn, let, var, if/else,
; while, return, assignment, calls, integer operators, short-circuit && and ||, characters.
; Types are skipped, not checked: the full compiler checks them when it compiles itself.
; Every local lives in a stack slot; expressions leave their result in rax.
;
; registers: rsi source, rdi output, rbx top of symbols, r15 local slots, ebp pass (0..2)
; token:     r12 kind (0 end, 1 name, 2 integer, else the characters), r13 value/start, r14 length
; memory:    0x800000 source, 0xC00000 symbols, 0x1000000 output; globals of the result 0x10000000
; symbol:    32 bytes: name, length, kind, value
; kinds:     1 const  2 global i64  3 global [i64]  4 global [u8]  5 function  6 local  9 keyword
; Pass 0 learns what each name is, pass 1 fixes addresses, pass 2 produces the final bytes.
; BEGIN TABLE
=add_ebx,32                83C320
=add_edx,32                83C220
=add_esi,eax               01C6
=add_r13,rax               4901C5
=add_r8,16                 4983C010
=add_rax,[rsp+16]          4803442410
=add_rbx,rax               4801C3
=add_rdi,r9                4C01CF
=add_rdx,32                4883C220
=and_rax,-8                4883E0F8
=call                      E8
=call_[rdx+24]             FF5218
=cmp_[r8],r12d             453920
=cmp_[rdx+8],r14           4C397208
=cmp_ah,61                 80FC3D
=cmp_ah,al                 38C4
=cmp_al,                   3C
=cmp_byte_ptr_[r13],117    41807D0075
=cmp_byte_ptr_[rdx+16],4   807A1004
=cmp_byte_ptr_[rdx+16],6   807A1006
=cmp_byte_ptr_[rdx+16],9   807A1009
=cmp_byte_ptr_[rsi],47     803E2F
=cmp_dl,10                 80FA0A
=cmp_dl,26                 80FA1A
=cmp_eax,                  3D
=cmp_eax,1                 83F801
=cmp_eax,10                83F80A
=cmp_eax,2                 83F802
=cmp_eax,6                 83F806
=cmp_ebp,3                 83FD03
=cmp_ecx,1                 83F901
=cmp_edx,                  81FA
=cmp_r12d,                 4181FC
=cmp_r12d,eax              4139C4
=cmp_r8d,                  4181F8
=cmp_rdx,rbx               4839DA
=dec_ecx                   FFC9
=dec_rsi                   48FFCE
=imul_r13,r13,10           4D6BED0A
=imul_r9,rax               4C0FAFC8
=inc_ebp                   FFC5
=inc_ecx                   FFC1
=inc_qword_ptr_[rsp]       48FF0424
=inc_r10                   49FFC2
=inc_r15                   49FFC7
=inc_r8d                   41FFC0
=inc_rsi                   48FFC6
=ja                        0F87
=jae                       0F83
=jb                        0F82
=jbe                       0F86
=jle                       0F8E
=jmp                       E9
=jmp_[rdx+24]              FF6218
=jmp_r10                   41FFE2
=jnz                       0F85
=jz                        0F84
=lea_ecx,[rdi-0xC00000]    8D8F000040FF
=lea_r13,[rsi-1]           4C8D6EFF
=lea_rax,[rax*8+8]         488D04C508000000
=lea_rax,[rcx+r9+7]        4A8D440907
=lea_rdx,[rbx-32]          488D53E0
=lea_rsi,[r8+5]            498D7005
=lodsb                     AC
=mov_[],eax                890425
=mov_[rax+0x1000000],ecx   898800000001
=mov_[rcx+0x1000000],eax   898100000001
=mov_[rcx+0x1000000],edx   899100000001
=mov_[rcx+0x1000008],edx   899108000001
=mov_[rdx+16],rax          48894210
=mov_[rdx+24],rax          48894218
=mov_[rdx+24],rcx          48894A18
=mov_[rdx+8],r14           4C897208
=mov_[rdx],eax             8902
=mov_[rdx],r13             4C892A
=mov_ah,[rsi]              8A26
=mov_al,[r10]              418A02
=mov_al,[rsi]              8A06
=mov_byte_ptr_[rbx],0      C60300
=mov_eax,                  B8
=mov_eax,[rdx+16]          8B4210
=mov_eax,[rdx+24]          8B4218
=mov_eax,edi               89F8
=mov_eax,r15d              4489F8
=mov_eax,r8d               4489C0
=mov_ebx,                  BB
=mov_ebx,edi               89FB
=mov_ecx,                  B9
=mov_ecx,[]                8B0C25
=mov_ecx,eax               89C1
=mov_ecx,r14d              4489F1
=mov_edi,                  BF
=mov_edi,eax               89C7
=mov_edx,                  BA
=mov_edx,eax               89C2
=mov_edx,ebx               89DA
=mov_edx,edi               89FA
=mov_esi,                  BE
=mov_r12d,eax              4189C4
=mov_r13,[rdx+24]          4C8B6A18
=mov_r13,rax               4989C5
=mov_r13d,                 41BD
=mov_r14,rsi               4989F6
=mov_r8d,                  41B8
=mov_rax,[rdx+24]          488B4218
=mov_rax,[rsp+24]          488B442418
=mov_rax,[rsp+8]           488B442408
=mov_rax,r13               4C89E8
=mov_rax,r15               4C89F8
=mov_rcx,r15               4C89F9
=mov_rdi,[rsp+16]          488B7C2410
=mov_rdi,[rsp+8]           488B7C2408
=mov_rdi,r13               4C89EF
=mov_rdx,[rsp]             488B1424
=mov_rsi,[rdx]             488B32
=mov_rsi,[rsp+8]           488B742408
=mov_rsi,rbx               4889DE
=movzx_ecx,byte_ptr_[r10]  410FB60A
=movzx_ecx,byte_ptr_[r8+4] 410FB64804
=neg_rcx                   48F7D9
=or_dl,32                  80CA20
=pop_r10                   415A
=pop_r12                   415C
=pop_r13                   415D
=pop_r14                   415E
=pop_r8                    4158
=pop_r9                    4159
=pop_rax                   58
=pop_rbx                   5B
=pop_rcx                   59
=pop_rdi                   5F
=pop_rdx                   5A
=pop_rsi                   5E
=push_0                    6A00
=push_1                    6A01
=push_2                    6A02
=push_4                    6A04
=push_5                    6A05
=push_6                    6A06
=push_60                   6A3C
=push_8                    6A08
=push_r13                  4155
=push_r14                  4156
=push_r8                   4150
=push_rax                  50
=push_rbx                  53
=push_rcx                  51
=push_rdi                  57
=push_rdx                  52
=push_rsi                  56
=rep_movsb                 F3A4
=repe_cmpsb                F3A6
=ret                       C3
=shl_eax,3                 C1E003
=shl_rcx,3                 48C1E103
=stosb                     AA
=stosd                     AB
=stosq                     48AB
=sub_[rdx+24],eax          294218
=sub_dl,48                 80EA30
=sub_dl,97                 80EA61
=sub_eax,                  2D
=sub_eax,4                 83E804
=sub_eax,48                83E830
=sub_eax,ecx               29C8
=sub_eax,edi               29F8
=sub_eax,edx               29D0
=sub_ecx,0x10000000        81E900000010
=sub_ecx,esi               29F1
=sub_edx,                  81EA
=sub_edx,32                83EA20
=sub_edx,esi               29F2
=sub_r14,r13               4D29EE
=sub_rax,[rdx+24]          482B4218
=sub_rsi,20                4883EE14
=syscall                   0F05
=test_al,al                84C0
=test_eax,eax              85C0
=test_ebp,ebp              85ED
=test_ecx,ecx              85C9
=test_edx,edx              85D2
=test_r12d,r12d            4585E4
=xor_ah,ah                 30E4
=xor_eax,eax               31C0
=xor_ebp,ebp               31ED
=xor_ecx,ecx               31C9
=xor_edi,edi               31FF
=xor_edx,edx               31D2
=xor_r12d,r12d             4531E4
=xor_r15d,r15d             4531FF
; END TABLE

; ELF header, program at 0x400000, 256 MB of zeroed memory
7F454C46020101000000000000000000 02003E0001000000
$start 00000000 4000000000000000 0000000000000000 00000000 4000 3800 0100 0000 0000 0000
01000000 07000000 0000000000000000 0000400000000000 0000400000000000
0010000000000000 0000001000000000 0010000000000000

; ---- start of every compiled program ----
:blob
7F454C46020101000000000000000000 02003E0001000000
B000400000000000 4000000000000000 0000000000000000 00000000 4000 3800 0200 0000 0000 0000
01000000 07000000 0000000000000000 0000400000000000 0000400000000000
:fix_size 0000000000000000 0000000000000000 0010000000000000
01000000 06000000 0000000000000000 0000001000000000 0000001000000000
0000000000000000 :fix_bss 0000000000000000 0010000000000000
  call :fix_main 00000000
  mov_edi,eax
  mov_eax, #60
  syscall
; built-in functions; arguments are on the stack, last one nearest
:b_sub                             ; sub(array, start, n): address, and n for the next read/write
  mov_rax,[rsp+8]
  488905 %b_len                    ; mov [rip+b_len],rax
  mov_rax,[rsp+24]
  add_rax,[rsp+16]
  ret
:b_len 0000000000000000
:b_read
  xor_eax,eax
  jmp %b_io
:b_write
  mov_eax, #1
:b_io
  mov_rdi,[rsp+16]
:b_io2
  mov_rsi,[rsp+8]
  488B15 %b_len                    ; mov rdx,[rip+b_len]
  syscall
  ret
:b_log
  mov_eax, #1
  mov_edi, #2
  jmp %b_io2
:b_exit
  mov_rdi,[rsp+8]
  mov_eax, #60
  syscall
:blob_end

; ---- initial symbols ----
:names 'c 'o 'n 's 't
:n1 'g 'l 'o 'b 'a 'l
:n2 'f 'n
:n3 'l 'e 't
:n4 'v 'a 'r
:n5 'i 'f
:n6 'e 'l 's 'e
:n7 'w 'h 'i 'l 'e
:n8 'r 'e 't 'u 'r 'n
:n9 't 'a 'r 'g 'e 't
:n10 's 'u 'b
:n11 'r 'e 'a 'd
:n12 'w 'r 'i 't 'e
:n13 'l 'o 'g
:n14 'e 'x 'i 't
:n_main 'm 'a 'i 'n
:symbols
$names 00000000 0500000000000000 0900000000000000 $k_const 00000000
$n1 00000000 0600000000000000 0900000000000000 $k_global 00000000
$n2 00000000 0200000000000000 0900000000000000 $k_fn 00000000
$n3 00000000 0300000000000000 0900000000000000 $k_let 00000000
$n4 00000000 0300000000000000 0900000000000000 $k_let 00000000
$n5 00000000 0200000000000000 0900000000000000 $k_if 00000000
$n6 00000000 0400000000000000 0900000000000000 $fail 00000000
$n7 00000000 0500000000000000 0900000000000000 $k_while 00000000
$n8 00000000 0600000000000000 0900000000000000 $k_return 00000000
$n9 00000000 0600000000000000 0900000000000000 $k_target 00000000
:builtins
$n10 00000000 0300000000000000 0500000000000000 $b_sub 00000000
$n11 00000000 0400000000000000 0500000000000000 $b_read 00000000
$n12 00000000 0500000000000000 0500000000000000 $b_write 00000000
$n13 00000000 0300000000000000 0500000000000000 $b_log 00000000
$n14 00000000 0400000000000000 0500000000000000 $b_exit 00000000
:symbols_end
:dummy 0000000000000000 0000000000000000 0300000000000000 0000000000000000
:bssp 00000000

; ---- operators: characters, code length, code for rax = rax op rcx ----
:ops
'+ 000000 03 4801C8 0000000000000000
'- 000000 03 4829C8 0000000000000000
'* 000000 04 480FAFC1 00000000000000
'/ 000000 05 489948F7F9 000000000000
'% 000000 08 489948F7F94889D0 000000
'& 000000 03 4821C8 0000000000000000
'| 000000 03 4809C8 0000000000000000
'^ 000000 03 4831C8 0000000000000000
'< '< 0000 03 48D3E0 0000000000000000
'> '> 0000 03 48D3F8 0000000000000000
'= '= 0000 09 4839C80F94C00FB6C0 0000
'! '= 0000 09 4839C80F95C00FB6C0 0000
'< 000000 09 4839C80F9CC00FB6C0 0000
'< '= 0000 09 4839C80F9EC00FB6C0 0000
'> 000000 09 4839C80F9FC00FB6C0 0000
'> '= 0000 09 4839C80F9DC00FB6C0 0000
'& '& 0000 00 0000000000000000000000
'| '| 0000 00 0000000000000000000000
:ops_end

; ---- driver ----
:start
  mov_ebx, #8388608
:rd
  xor_eax,eax
  xor_edi,edi
  mov_rsi,rbx
  mov_edx, #1048576
  syscall
  test_eax,eax
  jle %rd_end
  add_rbx,rax
  jmp %rd
:rd_end
  mov_byte_ptr_[rbx],0
  mov_edx, $builtins               ; built-ins live in the output, not here
:reloc
  mov_eax, $blob
  sub_eax, #4194304
  sub_[rdx+24],eax
  add_edx,32
  cmp_edx, $symbols_end
  jb %reloc
  mov_esi, $symbols
  mov_ecx, $symbols_end
  sub_ecx,esi
  mov_edi, #12582912
  rep_movsb
  mov_ebx,edi
  xor_ebp,ebp
:pass
  mov_esi, $blob
  mov_ecx, $blob_end
  sub_ecx,esi
  mov_edi, #16777216
  rep_movsb
  mov_esi, #8388608
  mov_eax, #268435456
  mov_[],eax $bssp
  call %tok
:top
  test_r12d,r12d
  jz %pass_end
  cmp_r12d, #1
  jnz %fail
  call %ref
  cmp_byte_ptr_[rdx+16],9
  jnz %fail
  call_[rdx+24]
  jmp %top
:pass_end
  inc_ebp
  cmp_ebp,3
  jnz %pass
  ; finish: call to main, file size, size of globals
  mov_r13d, $n_main
  push_4
  pop_r14
  call %ref
  mov_eax, $fix_main
  sub_eax, $blob
  mov_ecx,eax                      ; offset of the call operand in the output
  mov_eax,[rdx+24]
  sub_eax, #4194308
  sub_eax,ecx
  mov_[rcx+0x1000000],eax
  mov_eax, $fix_size
  sub_eax, $blob
  mov_ecx,eax
  mov_edx,edi
  sub_edx, #16777216
  mov_[rcx+0x1000000],edx
  mov_[rcx+0x1000008],edx
  mov_eax, $fix_bss
  sub_eax, $blob
  mov_ecx,[] $bssp
  sub_ecx,0x10000000
  mov_[rax+0x1000000],ecx
  mov_esi, #16777216
:wr
  mov_edx,edi
  sub_edx,esi
  jz %wr_end
  push_rdi
  push_1
  pop_rdi
  mov_eax,edi
  syscall
  pop_rdi
  test_eax,eax
  jle %fail
  add_esi,eax
  jmp %wr
:wr_end
  xor_edi,edi
  mov_eax, #60
  syscall
:fail                              ; show where: 60 characters of source on stderr
  push_60
  pop_rdx
  push_2
  pop_rdi
  push_1
  pop_rax
  sub_rsi,20
  syscall
  push_1
  pop_rdi
  mov_eax, #60
  syscall

; ---- tokens ----
:tok
  xor_eax,eax
  lodsb
  cmp_al, 20
  ja %tok1
  test_al,al
  jnz %tok
  dec_rsi                          ; stay at the end
  xor_r12d,r12d
  ret
:tok1
  cmp_al, '/
  jnz %tok2
  cmp_byte_ptr_[rsi],47
  jnz %tok2
:line
  lodsb
  cmp_al, 0A
  jnz %line
  jmp %tok
:tok2
  lea_r13,[rsi-1]
  call %class
  cmp_ecx,1
  jz %number
  jb %punct
:word
  mov_al,[rsi]
  call %class
  test_ecx,ecx
  jz %word_end
  inc_rsi
  jmp %word
:word_end
  mov_r14,rsi
  sub_r14,r13
  push_1
  pop_r12
  ret
:number
  sub_eax,48
  mov_r13,rax
:num1
  xor_eax,eax
  mov_al,[rsi]
  sub_eax,48
  cmp_eax,10
  jae %num_end
  imul_r13,r13,10
  add_r13,rax
  inc_rsi
  jmp %num1
:num_end
  push_2
  pop_r12
  ret
:punct
  cmp_al, ''
  jz %quote
  mov_ah,[rsi]
  cmp_ah,61                        ; == != <= >=
  jnz %pun1
  cmp_al, '=
  jz %pair
  cmp_al, '!
  jz %pair
  cmp_al, '<
  jz %pair
  cmp_al, '>
  jz %pair
:pun1
  cmp_ah,al                        ; && || << >>
  jnz %single
  cmp_al, '&
  jz %pair
  cmp_al, '|
  jz %pair
  cmp_al, '<
  jz %pair
  cmp_al, '>
  jz %pair
:single
  xor_ah,ah
  mov_r12d,eax
  ret
:pair
  inc_rsi
  mov_r12d,eax
  ret
:quote                             ; 'c'
  xor_eax,eax
  lodsb
  mov_r13,rax
  inc_rsi
  jmp %num_end
:class                             ; al -> ecx: 0 other, 1 digit, 2 letter or _
  xor_ecx,ecx
  mov_edx,eax
  sub_dl,48
  cmp_dl,10
  jb %class1
  mov_edx,eax
  or_dl,32
  sub_dl,97
  cmp_dl,26
  jb %class2
  cmp_al, '_
  jz %class2
  ret
:class2
  inc_ecx
:class1
  inc_ecx
  ret
:eat                               ; require token eax, then advance
  cmp_r12d,eax
  jnz %fail
  jmp %tok
:semi
  mov_eax, '; 000000
  jmp %eat

; ---- symbols ----
:lookup                            ; name r13, r14 -> rdx = newest entry, or 0
  lea_rdx,[rbx-32]
:look1
  cmp_edx, #12582912
  jb %look0
  cmp_[rdx+8],r14
  jnz %look2
  push_rsi
  push_rdi
  mov_rsi,[rdx]
  mov_rdi,r13
  mov_ecx,r14d
  repe_cmpsb
  pop_rdi
  pop_rsi
  jz %ret
:look2
  sub_edx,32
  jmp %look1
:look0
  xor_edx,edx
:ret
  ret
:ref                               ; like lookup, but unknown names stop the final passes
  call %lookup
  test_edx,edx
  jnz %ret
  test_ebp,ebp
  jnz %fail
  mov_edx, $dummy
  ret
:define                            ; global name r13, r14 gets kind eax, value rcx
  push_rax
  push_rcx
  call %lookup
  pop_rcx
  pop_rax
  test_edx,edx
  jnz %def1
:push_symbol
  mov_edx,ebx
  add_ebx,32
:def1
  mov_[rdx],r13
  mov_[rdx+8],r14
  mov_[rdx+16],rax
  mov_[rdx+24],rcx
  ret
:here                              ; ecx = address of the output position
  lea_ecx,[rdi-0xC00000]
  ret

; ---- output ----
:emit                              ; copies inline bytes: length, data
  pop_r10
  movzx_ecx,byte_ptr_[r10]
:emit1
  inc_r10
  mov_al,[r10]
  stosb
  dec_ecx
  jnz %emit1
  inc_r10
  jmp_r10
:value4                            ; low 32 bits of the symbol's value
  mov_rax,[rdx+24]
  stosd
  ret
:patch                             ; jump operand at rdx -> here
  mov_eax,edi
  sub_eax,edx
  sub_eax,4
  mov_[rdx],eax
  ret

; ---- expressions; the current token is loaded on entry and on exit ----
:expr
  call %prim
:expr1
  cmp_r12d, #1                     ; names, numbers and the end are never operators
  jbe %ret
  mov_r8d, $ops
:op1
  cmp_[r8],r12d
  jz %op2
  add_r8,16
  cmp_r8d, $ops_end
  jb %op1
  ret
:op2
  push_r8
  cmp_r12d, '& '& 0000
  jz %and
  cmp_r12d, '| '| 0000
  jz %or
  call %emit 01 50                 ; push rax
  call %tok
  call %prim
  call %emit 04 4889C158           ; mov rcx,rax  pop rax
  pop_r8
  push_rsi
  movzx_ecx,byte_ptr_[r8+4]
  lea_rsi,[r8+5]
  rep_movsb
  pop_rsi
  jmp %expr1
:and
  call %emit 05 4885C00F84         ; test rax,rax  jz
  jmp %logic
:or
  call %emit 05 4885C00F85         ; test rax,rax  jnz
:logic
  push_rdi
  stosd
  call %tok
  call %prim
  pop_rdx
  call %patch
  pop_r8
  jmp %expr1

:prim
  cmp_r12d, #2
  jz %integer
  cmp_r12d, '( 000000
  jz %paren
  cmp_r12d, #1
  jnz %fail
  call %ref
  push_rdx
  call %tok
  pop_rdx
  cmp_r12d, '( 000000
  jz %call
  cmp_r12d, '[ 000000
  jz %index
  mov_eax,[rdx+16]
  cmp_eax,1
  jz %constant
  cmp_eax,6
  jz %local
  cmp_eax,2
  jz %global
  call %emit 01 B8                 ; mov eax, address of array
  jmp %value4
:local
  call %emit 03 488B85             ; mov rax,[rbp+value]
  jmp %value4
:global
  call %emit 04 488B0425           ; mov rax,[value]
  jmp %value4
:constant
  mov_r13,[rdx+24]
  call %emit 02 48B8
  mov_rax,r13
  stosq
  ret
:integer
  call %emit 02 48B8               ; mov rax, imm64
  mov_rax,r13
  stosq
  jmp %tok
:paren
  call %tok
  call %expr
:close
  mov_eax, ') 000000
  jmp %eat
:index                             ; array element
  push_rdx
  call %tok
  call %expr
  mov_eax, '] 000000
  call %eat
  pop_rdx
  cmp_byte_ptr_[rdx+16],4
  jz %byte
  call %emit 04 488B04C5           ; mov rax,[rax*8+value]
  jmp %value4
:byte
  call %emit 03 0FB680             ; movzx eax, byte [rax+value]
  jmp %value4
:call                              ; symbol rdx, current token (
  push_rdx
  push_0
  call %tok
  cmp_r12d, ') 000000
  jz %called
:arg
  call %expr
  call %emit 01 50                 ; push rax
  inc_qword_ptr_[rsp]
  cmp_r12d, ', 000000
  jnz %called
  call %tok
  jmp %arg
:called
  call %close
  pop_r8
  pop_rdx
  call %emit 01 E8                 ; call
  call %here
  mov_eax,[rdx+24]
  sub_eax,ecx
  sub_eax,4
  stosd
  call %emit 03 4881C4             ; add rsp, 8 * arguments
  mov_eax,r8d
  shl_eax,3
  stosd
  ret

; ---- statements ----
:block
  mov_eax, '{ 000000
  call %eat
  push_rbx
:block1
  cmp_r12d, '} 000000
  jz %block2
  call %stmt
  jmp %block1
:block2
  pop_rbx                          ; names of the block end here
  jmp %tok
:stmt
  cmp_r12d, #1
  jnz %fail
  call %ref
  cmp_byte_ptr_[rdx+16],9
  jnz %s_name
  jmp_[rdx+24]
:s_name
  push_rdx
  call %tok
  pop_rdx
  cmp_r12d, '( 000000
  jnz %s_name1
  call %call
  jmp %semi
:s_name1
  push_rdx
  cmp_r12d, '[ 000000
  jz %s_index
  mov_eax, '= 000000
  call %eat
  call %expr
  pop_rdx
  call %store
  jmp %semi
:s_index
  call %tok
  call %expr
  call %emit 01 50                 ; push rax
  mov_eax, '] 000000
  call %eat
  mov_eax, '= 000000
  call %eat
  call %expr
  call %emit 01 59                 ; pop rcx
  pop_rdx
  cmp_byte_ptr_[rdx+16],4
  jz %s_byte
  call %emit 04 488904CD           ; mov [rcx*8+value],rax
  call %value4
  jmp %semi
:s_byte
  call %emit 02 8881               ; mov [rcx+value],al
  call %value4
  jmp %semi
:store                             ; variable rdx = rax
  cmp_byte_ptr_[rdx+16],6
  jz %store_local
  call %emit 04 48890425           ; mov [value],rax
  jmp %value4
:store_local
  call %emit 03 488985             ; mov [rbp+value],rax
  jmp %value4
:skip_to                           ; advance until the current token is eax
  push_rax
  call %tok
  pop_rax
  test_r12d,r12d
  jz %fail
  cmp_r12d,eax
  jnz %skip_to
  ret
:k_let
  call %tok
  push_r13
  push_r14
  mov_eax, '= 000000
  call %skip_to
  call %tok
  call %expr
  pop_r14
  pop_r13
  inc_r15
  mov_rcx,r15
  neg_rcx
  shl_rcx,3
  push_6
  pop_rax
  call %push_symbol
  call %store
  jmp %semi
:k_if
  call %tok
  call %expr
  call %emit 05 4885C00F84         ; test rax,rax  jz
  push_rdi
  stosd
  call %block
  cmp_r12d, #1
  jnz %no_else
  call %lookup
  test_edx,edx
  jz %no_else
  cmp_byte_ptr_[rdx+16],9
  jnz %no_else
  mov_rax,[rdx+24]
  cmp_eax, $fail                   ; 'else' is the keyword without a handler
  jnz %no_else
  call %emit 01 E9                 ; jmp over the else part
  pop_rdx
  push_rdi
  stosd
  call %patch
  call %tok
  cmp_r12d, '{ 000000
  jz %else_block
  call %stmt
  jmp %no_else
:else_block
  call %block
:no_else
  pop_rdx
  jmp %patch
:k_while
  push_rdi
  call %tok
  call %expr
  call %emit 05 4885C00F84
  push_rdi
  stosd
  call %block
  call %emit 01 E9
  pop_rdx
  pop_rax
  sub_eax,edi
  sub_eax,4
  stosd
  jmp %patch
:k_return
  call %tok
  cmp_r12d, '; 000000
  jz %return1
  call %expr
:return1
  call %emit 02 C9C3               ; leave  ret
  jmp %semi

; ---- declarations ----
:k_target
  mov_eax, '; 000000
  call %skip_to
  jmp %tok
:number_or_const                   ; -> rax
  mov_rax,r13
  cmp_r12d, #2
  jz %ret
  call %ref
  mov_rax,[rdx+24]
  ret
:k_const
  call %tok
  push_r13
  push_r14
  mov_eax, '= 000000
  call %skip_to
  call %tok
  call %number_or_const
  pop_r14
  pop_r13
  push_rax
  pop_rcx
  push_1
  pop_rax
  call %define
  call %tok
  jmp %semi
:k_global                          ; r8 kind, r9 bytes
  call %tok
  push_r13
  push_r14
  call %tok
  call %tok
  push_2
  pop_r8
  push_8
  pop_r9
  cmp_r12d, '[ 000000
  jnz %global3
  call %tok
  inc_r8d                          ; [i64: N]
  cmp_byte_ptr_[r13],117
  jnz %global2
  inc_r8d                          ; [u8: N]
  push_1
  pop_r9
:global2
  call %tok
  call %tok
  call %number_or_const
  imul_r9,rax
  call %tok
:global3
  call %tok
  pop_r14
  pop_r13
  cmp_r12d, '= 000000
  jz %global_text
  mov_ecx,[] $bssp
  lea_rax,[rcx+r9+7]
  and_rax,-8
  mov_[],eax $bssp
  mov_eax,r8d
  call %define
  jmp %semi
:global_text                       ; the string is placed between functions
  call %here
  mov_eax,r8d
  call %define
  push_rdi
:text1
  lodsb
  cmp_al, '"
  jnz %text1
:text2
  lodsb
  cmp_al, '"
  jz %text3
  stosb
  jmp %text2
:text3
  pop_rdi
  add_rdi,r9
  call %tok
  jmp %semi
:k_fn
  call %tok
  call %here
  push_5
  pop_rax
  call %define
  push_rbx
  call %tok
  call %tok
  xor_r15d,r15d                    ; counts parameters
:param
  cmp_r12d, ') 000000
  jz %params_end
  push_6
  pop_rax
  mov_rcx,r15
  call %push_symbol
  inc_r15
:param_type
  call %tok
  cmp_r12d, ') 000000
  jz %params_end
  cmp_r12d, ', 000000
  jnz %param_type
  call %tok
  jmp %param
:params_end
  mov_rdx,[rsp]
:param_offset                      ; parameter i is at rbp + 16 + 8*(n-1-i)
  cmp_rdx,rbx
  jae %params_done
  mov_rax,r15
  sub_rax,[rdx+24]
  lea_rax,[rax*8+8]
  mov_[rdx+24],rax
  add_rdx,32
  jmp %param_offset
:params_done
  mov_eax, '{ 000000
  call %skip_to
  xor_r15d,r15d                    ; counts local slots
  call %emit 07 554889E54881EC     ; push rbp  mov rbp,rsp  sub rsp, frame
  push_rdi
  stosd
  call %block
  call %emit 04 31C0C9C3           ; xor eax,eax  leave  ret
  pop_rdx
  mov_eax,r15d
  shl_eax,3
  mov_[rdx],eax
  pop_rbx
  ret
