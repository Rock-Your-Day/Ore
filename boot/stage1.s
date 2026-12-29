; stage1 - a tiny macro assembler, written in its own language.
; It knows no instructions. Its input defines every mnemonic it uses:
;   =name HEX    define a mnemonic        name        emit its bytes
;   :label       define a label           HEX         emit literal bytes (pairs, upper case)
;   %label       emit label - next (4 bytes, for call and jumps)
;   $label       emit the label's address (4 bytes)
;   #123  #-1    emit a 4-byte number     'c          emit one character
; stdin -> stdout. Unknown names, bad digits and duplicate labels stop with exit code 1.
; BEGIN TABLE
=add_edx,16                 83C210
=add_edx,eax                01C2
=add_r13,16                 4983C510
=add_rbx,rax                4801C3
=call                       E8
=cmp_[rdx+12],ebp           396A0C
=cmp_[rdx+4],ecx            394A04
=cmp_al,                    3C
=cmp_byte_ptr_[rbx],45      803B2D
=cmp_byte_ptr_[rsi],32      803E20
=cmp_rdx,r13                4C39EA
=cmp_rsi,r12                4C39E6
=dec_ecx                    FFC9
=dec_rbx                    48FFCB
=imul_edx,edx,10            6BD20A
=inc_ebp                    FFC5
=inc_ecx                    FFC1
=inc_r14d                   41FFC6
=inc_rbx                    48FFC3
=inc_rsi                    48FFC6
=ja                         0F87
=jae                        0F83
=jb                         0F82
=jbe                        0F86
=jle                        0F8E
=jmp                        E9
=jnz                        0F85
=jz                         0F84
=lea_r8,[rsi-1]             4C8D46FF
=lea_rbx,[rsi-1]            488D5EFF
=lodsb                      AC
=mov_[r13+12],ebp           41896D0C
=mov_[r13+4],ecx            41894D04
=mov_[r13+8],r8d            45894508
=mov_[r13],ebx              41895D00
=mov_al,[rbx]               8A03
=mov_byte_ptr_[rbx],10      C6030A
=mov_eax,[rdx+8]            8B4208
=mov_ebx,                   BB
=mov_ebx,[rdx+8]            8B5A08
=mov_edi,                   BF
=mov_edi,eax                89C7
=mov_edi,ebx                89DF
=mov_edx,                   BA
=mov_edx,eax                89C2
=mov_esi,                   BE
=mov_esi,[rdx]              8B32
=mov_r12,rbx                4989DC
=mov_r13d,0xC00000          41BD0000C000
=mov_r8d,edi                4189F8
=mov_rcx,rsi                4889F1
=mov_rdx,rdi                4889FA
=mov_rsi,rbx                4889DE
=movzx_eax,byte_ptr_[rbx+1] 0FB64301
=movzx_eax,byte_ptr_[rbx]   0FB603
=neg_eax                    F7D8
=or_eax,edx                 09D0
=pop_rax                    58
=pop_rcx                    59
=pop_rdi                    5F
=pop_rsi                    5E
=push_1                     6A01
=push_60                    6A3C
=push_rcx                   51
=push_rdi                   57
=push_rsi                   56
=repe_cmpsb                 F3A6
=ret                        C3
=shl_eax,4                  C1E004
=stosb                      AA
=stosd                      AB
=sub_al,48                  2C30
=sub_al,7                   2C07
=sub_eax,                   2D
=sub_eax,4                  83E804
=sub_eax,edi                29F8
=sub_edx,                   81EA
=sub_rcx,rbx                4829D9
=syscall                    0F05
=test_eax,eax               85C0
=test_ebp,ebp               85ED
=test_edx,edx               85D2
=test_r14d,r14d             4585F6
=xchg_eax,edx               92
=xor_eax,eax                31C0
=xor_ebp,ebp                31ED
=xor_edi,edi                31FF
=xor_edx,edx                31D2
=xor_r14d,r14d              4531F6
; END TABLE

; ELF header, program at 0x400000, 32 MB of zeroed memory
7F454C46020101000000000000000000 02003E0001000000
$start 00000000 4000000000000000 0000000000000000 00000000 4000 3800 0100 0000 0000 0000
01000000 07000000 0000000000000000 0000400000000000 0000400000000000
0010000000000000 0000000200000000 0010000000000000
; file size is rounded up to one page (4096); the rest of that page reads as zero

; memory: 0x800000 source, 0xC00000 symbols (16 bytes: name, length, value, kind), 0x1000000 output
; r12 end of source, r13 end of symbols, r14 pass number, rsi read position, rdi write position
:start
  mov_ebx, #8388608
:read
  xor_eax,eax
  xor_edi,edi
  mov_rsi,rbx
  mov_edx, #65536
  syscall
  test_eax,eax
  jle %loaded
  add_rbx,rax
  jmp %read
:loaded
  mov_byte_ptr_[rbx],10            ; so that comments always end
  mov_r12,rbx
  mov_r13d,0xC00000
  xor_r14d,r14d
:pass
  mov_esi, #8388608
  mov_edi, #16777216
:next
  cmp_rsi,r12
  jae %end
  lodsb
  cmp_al, 20
  jbe %next
  cmp_al, ';
  jz %comment
  lea_rbx,[rsi-1]                  ; rbx = token, rcx = its length
:scan
  cmp_byte_ptr_[rsi],32
  jbe %scanned
  inc_rsi
  jmp %scan
:scanned
  mov_rcx,rsi
  sub_rcx,rbx
  inc_rbx                          ; assume a one-character prefix
  dec_ecx
  xor_ebp,ebp                      ; kind 0: label
  cmp_al, ':
  jz %label
  cmp_al, '%
  jz %relative
  cmp_al, '$
  jz %absolute
  cmp_al, '#
  jz %decimal
  cmp_al, ''
  jz %char
  inc_ebp                          ; kind 1: mnemonic
  cmp_al, '=
  jz %define
  dec_rbx                          ; no prefix after all
  inc_ecx
  call %find
  test_edx,edx
  jz %hex
  mov_ebx,[rdx+8]
:hex                               ; hex pairs at rbx until a blank
  movzx_eax,byte_ptr_[rbx]
  cmp_al, 20
  jbe %next
  call %nibble
  shl_eax,4
  mov_edx,eax
  movzx_eax,byte_ptr_[rbx+1]
  call %nibble
  or_eax,edx
  stosb
  inc_rbx
  inc_rbx
  jmp %hex
:nibble
  sub_al,48
  cmp_al, 0A
  jb %return
  sub_al,7
  cmp_al, 0A
  jb %fail
  cmp_al, 10
  jae %fail
:return
  ret
:fail
  push_1
  pop_rdi
  push_60
  pop_rax
  syscall
:comment
  lodsb
  cmp_al, 0A
  jnz %comment
  jmp %next
:label
  mov_r8d,edi                      ; value = output position
  jmp %add
:define
  lodsb                            ; find the body
  cmp_al, 20
  jbe %define
  lea_r8,[rsi-1]                   ; value = address of the hex digits
:body
  lodsb
  cmp_al, 20
  ja %body
:add
  test_r14d,r14d
  jnz %next                        ; definitions are collected in pass 0 only
  call %find
  test_edx,edx
  jnz %fail
  mov_[r13],ebx
  mov_[r13+4],ecx
  mov_[r13+8],r8d
  mov_[r13+12],ebp
  add_r13,16
  jmp %next
:find                              ; (rbx, ecx, kind ebp) -> edx = entry or 0
  mov_edx, #12582912
:find_next
  cmp_rdx,r13
  jae %find_none
  cmp_[rdx+4],ecx
  jnz %find_skip
  cmp_[rdx+12],ebp
  jnz %find_skip
  push_rsi
  push_rdi
  push_rcx
  mov_esi,[rdx]
  mov_edi,ebx
  repe_cmpsb
  pop_rcx
  pop_rdi
  pop_rsi
  jz %return
:find_skip
  add_edx,16
  jmp %find_next
:find_none
  xor_edx,edx
  ret
:value                             ; eax = value of label; missing is an error in pass 1
  call %find
  xor_eax,eax
  test_edx,edx
  jnz %value_ok
  test_r14d,r14d
  jnz %fail
  ret
:value_ok
  mov_eax,[rdx+8]
  ret
:relative
  call %value
  sub_eax,edi
  sub_eax,4
  stosd
  jmp %next
:absolute
  call %value
  sub_eax, #12582912               ; output buffer address -> load address
  stosd
  jmp %next
:decimal
  xor_edx,edx
  xor_ebp,ebp                      ; ebp = 1 for negative
  cmp_byte_ptr_[rbx],45
  jnz %digit
  inc_ebp
  inc_rbx
:digit
  movzx_eax,byte_ptr_[rbx]
  inc_rbx
  cmp_al, 20
  jbe %number
  sub_al,48
  cmp_al, 0A
  jae %fail
  imul_edx,edx,10
  add_edx,eax
  jmp %digit
:number
  xchg_eax,edx
  test_ebp,ebp
  jz %positive
  neg_eax
:positive
  stosd
  jmp %next
:char
  mov_al,[rbx]
  stosb
  jmp %next
:end
  test_r14d,r14d
  jnz %write
  inc_r14d
  jmp %pass
:write
  mov_rdx,rdi
  sub_edx, #16777216
  push_1
  pop_rax
  mov_edi,eax
  mov_esi, #16777216
  syscall
  xor_edi,edi
  push_60
  pop_rax
  syscall
