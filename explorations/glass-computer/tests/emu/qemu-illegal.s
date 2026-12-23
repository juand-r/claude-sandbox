# Runs a list of words under qemu-riscv32 and expects an illegal instruction
# signal from each one. In the list every word is followed by an ebreak, which
# ends this program if the word is executed after all. Exit code 0: every word
# was refused.
    .option norvc
    .equ LIST, 0x100000              # words, each followed by ebreak
    .equ COUNT, 0x30000              # address of the number of words
    .equ SIGILL, 4
    .equ SA_NODEFER, 0x40000000      # the next signal may come while this one is handled
    .globl _start
_start:
    li a7, 134                       # rt_sigaction(SIGILL, action, 0, 8)
    li a0, SIGILL
    la a1, action
    li a2, 0
    li a3, 8
    ecall
    mv s2, sp                        # the stack starts here again for every word
    li s3, LIST
    li s4, COUNT
    lw s4, 0(s4)
    slli s4, s4, 3
    add s4, s4, s3                   # end of the list
next:
    mv sp, s2
    beq s3, s4, good
    jr s3
handler:                             # a1 points to siginfo; the address of the instruction is at 12
    lw t0, 12(a1)
    bne t0, s3, bad
    addi s3, s3, 8
    j next                           # never returns from the signal, which is fine here
good:
    li a0, 0
    j exit
bad:
    li a0, 1
exit:
    li a7, 93
    ecall
    .balign 4
action:
    .word handler, SA_NODEFER, 0, 0
