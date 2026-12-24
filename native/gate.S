// The two backends expect a Linux-style register contract. Save the
// volatile integer arguments and align the stack before entering C.
.section .gate,"ax",@progbits
.globl gate
gate:
    push %rbp
    mov %rsp,%rbp
    push %rdi
    push %rsi
    push %rdx
    push %r8
    push %r9
    push %r10
    and $-16,%rsp
    call host_read
    lea -48(%rbp),%rsp
    pop %r10
    pop %r9
    pop %r8
    pop %rdx
    pop %rsi
    pop %rdi
    pop %rbp
    ret
.section .note.GNU-stack,"",@progbits
