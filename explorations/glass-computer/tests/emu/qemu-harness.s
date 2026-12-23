# Runs around a test program under qemu-riscv32: sets x1 to x15, jumps to
# address 0, and afterwards writes the registers and the RAM to standard output.
    .option norvc
    .equ RAM, 0x20000
    .equ RAM_BYTES, 0x1800
    .equ REGISTERS, 0x30000          # 16 words: initial values, later final values
    .globl _start, done
_start:
    li x31, REGISTERS
    lw x1, 4(x31)
    lw x2, 8(x31)
    lw x3, 12(x31)
    lw x4, 16(x31)
    lw x5, 20(x31)
    lw x6, 24(x31)
    lw x7, 28(x31)
    lw x8, 32(x31)
    lw x9, 36(x31)
    lw x10, 40(x31)
    lw x11, 44(x31)
    lw x12, 48(x31)
    lw x13, 52(x31)
    lw x14, 56(x31)
    lw x15, 60(x31)
    jr x0
done:
    li x31, REGISTERS
    sw x0, 0(x31)
    sw x1, 4(x31)
    sw x2, 8(x31)
    sw x3, 12(x31)
    sw x4, 16(x31)
    sw x5, 20(x31)
    sw x6, 24(x31)
    sw x7, 28(x31)
    sw x8, 32(x31)
    sw x9, 36(x31)
    sw x10, 40(x31)
    sw x11, 44(x31)
    sw x12, 48(x31)
    sw x13, 52(x31)
    sw x14, 56(x31)
    sw x15, 60(x31)
    li a7, 64                        # write(1, registers, 64)
    li a0, 1
    mv a1, x31
    li a2, 64
    ecall
    li a7, 64                        # write(1, RAM, 6144)
    li a0, 1
    li a1, RAM
    li a2, RAM_BYTES
    ecall
    li a7, 93                        # exit(0)
    li a0, 0
    ecall
