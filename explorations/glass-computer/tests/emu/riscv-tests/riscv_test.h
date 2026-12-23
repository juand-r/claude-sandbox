// Environment for the official RISC-V tests on the Glass computer. It takes the
// place of env/p/riscv_test.h, which is made for a machine with control
// registers, traps, 32 registers and one memory for program and data.
//
// - Data lies in table memory at the start and is copied to RAM, because a
//   program cannot read its own program memory and RAM is random at power-up.
// - Registers x1 to x15 start at zero, as in the original; x16 to x31 and
//   control registers do not exist.
// - A test ends with ecall. As in the original, a0 is 0 and gp is 1 after
//   success, and after a failure both are twice the test number plus one. The
//   original also puts a system call number into a7, which does not exist here.

#ifndef GLASS_RISCV_TEST_H
#define GLASS_RISCV_TEST_H

#define TESTNUM gp

#define RVTEST_RV64U
#define RVTEST_RV32U

#define RVTEST_CODE_BEGIN                                               \
        .section .text.init;                                            \
        .globl _start;                                                  \
_start: la a0, data_in_tables;                                          \
        la a1, data_start;                                              \
        la a2, data_end;                                                \
        j 2f;                                                           \
1:      lw a3, 0(a0);                                                   \
        sw a3, 0(a1);                                                   \
        addi a0, a0, 4;                                                 \
        addi a1, a1, 4;                                                 \
2:      bltu a1, a2, 1b;                                                \
        li x1, 0; li x2, 0; li x3, 0; li x4, 0; li x5, 0;               \
        li x6, 0; li x7, 0; li x8, 0; li x9, 0; li x10, 0;              \
        li x11, 0; li x12, 0; li x13, 0; li x14, 0; li x15, 0;

#define RVTEST_CODE_END

#define RVTEST_PASS                                                     \
        fence;                                                          \
        li TESTNUM, 1;                                                  \
        li a0, 0;                                                       \
        ecall

#define RVTEST_FAIL                                                     \
        fence;                                                          \
1:      beqz TESTNUM, 1b;                                               \
        sll TESTNUM, TESTNUM, 1;                                        \
        or TESTNUM, TESTNUM, 1;                                         \
        addi a0, TESTNUM, 0;                                            \
        ecall

#define RVTEST_DATA_BEGIN .align 4; .global begin_signature; begin_signature:
#define RVTEST_DATA_END .align 4; .global end_signature; end_signature:

#endif
