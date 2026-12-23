# The language Pane

Programs for the Glass computer are written in Pane. The source text is printed on
the chip, next to the instructions it turns into. So the language is small, and it
is made to be read by people who do not program. It looks like Python, but every
value is a whole number. A program is a text file whose name ends in `.pane`.
`lang/examples/` has some. This compiles one of them to `build/ball.json` and prints the
instructions next to the lines they come from: `node lang/cli.mjs lang/examples/ball.pane
--list`.

    # A teal line moves up and down the screen.
    const ROW = 16                # one row of the screen is 16 numbers
    const TEAL = 0x5555           # eight teal pixels

    var y                         # the row where the line is now

    fun fill(row, colour):        # paints one whole row
        for x in 0..ROW:
            screen[row * ROW + x] = colour

    fun main():
        step = 1
        while 1:
            fill(y, 0)            # wipe the old line
            if y + step < 0 or y + step > 143:
                step = -step
            y += step
            fill(y, TEAL)
            sleep()               # wait for the next tick, 1/64 second

## 1. Lines and names

- One statement per line. A line that ends with a comma goes on on the next line.
- `#` starts a comment. A comment at the end of a line belongs to that line. Comment
  lines of their own belong to the line directly below them, if that line has no
  comment at its end. The page shows these comments as explanations.
- A line that ends with a colon opens a block. The lines of the block are indented
  with spaces, all by the same amount. Tabs are not allowed.
- A name starts with a letter and goes on with letters, digits and underscores.
  Capital and small letters are different.
- A name means one thing. A parameter or a local variable cannot have the name of a
  constant, a global variable, a table or a function. Two functions may use the same
  local name; they do not share the variable.
- These words cannot be names: `const var table fun if elif else while for in return
  break continue and or not bytes halves words screen KEYS TIME TONE sleep halt`.

## 2. Numbers

Every value is a whole number from -2147483648 to 2147483647 (32 bits with a sign).
A result that does not fit wraps around: 2147483647 + 1 is -2147483648.

Numbers are written as `180`, as `0x0F00` (base 16) or as `0b0110` (base 2), and `_`
may stand between digits. The last two forms can fill all 32 bits, so `0xFFFFFFFF` is
-1.

0 counts as false, every other number as true. Comparisons, `and`, `or` and `not` give
1 for true and 0 for false.

## 3. Declarations

Declarations stand at the left margin. A function can use everything that is declared
anywhere in the file. A declaration can use only constants that stand above it.

    const COLS = 10                       # a name for a number
    const CELLS = COLS * 18               # the compiler works it out
    var score                             # a global variable, starts at 0
    var lives = 3                         # starts at 3, this must be a constant
    var board bytes[CELLS]                # an array: board[0] to board[179], all 0
    table shapes halves = 0x0F00, 0x2222, # numbers that never change
        0x00F0, 0x4444

| kind of array or table | one element takes | an element can hold |
|---|---|---|
| `bytes` | 1 byte | 0 to 255 |
| `halves` | 2 bytes | 0 to 65535 |
| `words` | 4 bytes | any number |

Storing into `bytes` or `halves` keeps only the lowest 8 or 16 bits: 257 becomes 1 and
-1 becomes 255. The numbers of a table must fit. Arrays and tables are used one element
at a time; they cannot be copied, compared or passed to a function as a whole.

## 4. Functions and local variables

    fun inside(x, y):             # is this square on the board?
        if x < 0 or x >= COLS:
            return 0
        return y < 18

- A function has at most six parameters. Parameters are local variables that start
  with the values given in the call. A function may call itself.
- A name that is given a value inside a function, and is not the name of a global
  variable, is a local variable. It lives until the function returns, and every call
  has its own. The compiler refuses to read a local variable that may not have a value
  yet.
- `return` ends the function. If a function gives a value back anywhere, every way
  through it must end in `return` with a value. If not, it ends after its last line,
  and it can only be called as a statement of its own.

## 5. Statements

    x = 5                 # give a variable a value
    x += 2                # the same as x = x + 2, and -= is the same for minus
    board[3] = x          # store into an array, += and -= work here too
    draw(x, y)            # call a function, a value it gives back is dropped

    if x < 0:             # runs one of the blocks; elif and else can be left out
        x = 0
    elif x > 9:
        x = 9
    else:
        n += 1

    while x > 0:          # tests, runs the block, tests again
        x -= 1

    for i in 0..4:        # i is 0, 1, 2, 3
        board[i] = 0

- `for i in a..b` works out a and then b, once, before the loop. Then i counts up by
  one from a and stops before b. If a is not less than b, the block does not run. The
  loop variable exists only inside its loop, cannot be given a value there, and cannot
  share its name with another variable of the function.
- `break` leaves the innermost loop. `continue` skips the rest of the block and goes on
  with the next round of the innermost loop.
- An assignment works out the right side first, then the index, then it stores.
  `a[i] += e` works out i once, reads the element, works out e, adds and stores.

## 6. Operators

| from strongest to weakest | meaning |
|---|---|
| `-x` `~x` | negative; every bit flipped |
| `*` `/` `%` | times, divided by, remainder |
| `+` `-` | plus, minus |
| `<<` `>>` `>>>` | shift the bits left; right with copies of the sign bit; right with zeros |
| `&` | bits that are 1 in both |
| `^` | bits that are 1 in exactly one |
| `\|` | bits that are 1 in at least one |
| `==` `!=` `<` `<=` `>` `>=` | comparisons, with sign |
| `not` | 1 if the value is 0, else 0 |
| `and` | |
| `or` | |

- Operators of the same strength go from left to right. Comparisons do not chain: write
  `0 <= x and x < 10`, not `0 <= x < 10`.
- `/` drops the fraction: 7 / 2 is 3 and -7 / 2 is -3. The remainder has the sign of the
  left number: -7 % 2 is -1. As on RISC-V processors x / 0 is -1, x % 0 is x,
  -2147483648 / -1 is -2147483648, and -2147483648 % -1 is 0.
- Shifts use only the lowest five bits of the distance: x << 33 is x << 1.
- Operands are worked out from left to right, each one completely before the next, and
  so are the arguments of a call. `a and b` works out b only if a is true, `a or b` only
  if a is false.
- Work that cannot change anything may be left out: `x * 0` does not read x. Calls and
  array elements are always worked out.

## 7. Built in

| name | what it is |
|---|---|
| `screen` | array of 2304 `halves`, the picture. 128 x 144 pixels, 16 elements per row, 8 pixels per element, two bits per pixel, the leftmost pixel in the lowest bits. 1 is teal, 2 amber, 3 white, 0 dark |
| `KEYS` | the keys that are down now: 1 left, 2 right, 4 down, 8 turn, 16 drop, 32 start, added up. Can only be read |
| `TIME` | clock cycles since the start, about a million per second. Can only be read |
| `TONE` | half the length of one sound wave in clock cycles, minus one; 0 is silence. Can be set and read, holds 0 to 65535 |
| `sleep()` | waits for the next tick. There are 64 ticks per second |
| `halt()` | stops the machine for good |

## 8. Start, end, limits, checks

When the machine starts, all memory is set to 0: every variable, every array, the
screen. Then variables with a start value get it, and `main()` runs. A program must
have a `main`, without parameters. When `main` ends, the machine stops.

The program memory holds 4096 instructions and the tables 2048 bytes. Global variables
and arrays share 1536 bytes with the stack, where functions keep what does not fit into
registers. Every global takes a multiple of 4 bytes. One expression can have up to 300
operators.

The compiler refuses what is certainly wrong: a constant index outside the array,
division by the constant 0, a shift by a constant outside 0 to 31. An index that is
wrong only when the program runs is not noticed: the program reads or changes some other
memory, or the machine stops with a fault. In checked mode, meant for testing, the
program tests every index first. If one is wrong, or if functions that call themselves
use up the stack, the machine stops at an `ebreak` instruction instead of using the wrong
memory, and `debug.line[pc / 4]` is the line. The option is `--checked`, or
`compile(source, { checked: true })`.

## 9. What the compiler records

This part is for people who work on the page. `docs/ARCHITECTURE.md`, section 7.1, has
the format. The tests compare most of this with what the machine does while random
programs run.

**Statements**

- Every instruction belongs to one line and, except in the runtime and at the start and
  end of a function, to one statement. A statement that can run has at least one
  instruction, except `else`, `if` and `while` with a constant condition. Lines that can
  never run get no instructions.
- Statements hand values to each other only through variables, arrays, arguments and
  return values, never through a register that has no name in the source.
- `parent` of a statement is the `if`, `elif`, `else`, `while` or `for` whose block it
  stands in. `parent` of an `elif` or `else` is the `if` or `elif` before it, because
  that one's test decides whether it is reached. An `else` has no test of its own.
- `target` is the variable or array that a statement writes, or `TONE`; for `for` it is
  the loop variable.

**Roles**

| role | what the instruction does |
|---|---|
| `value` | works out a value or stores it |
| `address` | finds the place of an array element |
| `test` | works out a condition or branches on it |
| `loop` | starts, counts or ends a `for` loop |
| `jump` | goes somewhere else in the same function, or returns |
| `call` | puts an argument into its register, calls, sleeps or halts |
| `frame` | makes room on the stack, saves and restores registers |

- The test of an `if`, `elif` or `while` is one piece: all instructions of that statement
  whose role is not `jump`. Its block begins directly behind it. Every branch that leaves
  the test goes to the block or to one other place, where the program goes on if the
  condition is false. (Only a block without instructions is an exception.)
- An `elif` or `else` can begin with a `j` of role `jump`. That is the way around it for
  the block above. The `j` of role `jump` at the end of a `while` leads back to the test.
- The start of a `for` puts a into the loop variable, works out b and has a `bge` to the
  end of the loop. If it is certain that the block runs, there is no `bge`. The end of
  each round is `addi` and `blt`.

**Names and places**

- `locals` says where a local variable is: in register `reg` or at address sp + `stack`.
  An entry holds whenever an instruction with an index from `from` up to but not including
  `to` is about to run. Outside its ranges the variable has no value, or its place is used
  for something else.
- `globals` begins with `screen`, which has line 0. `array` tells whether a name needs an
  index, because an array can have a single element.
- `memory.variables` is the number of bytes that the global variables take.
  `memory.stack` is the most that the stack can take, or null if functions call themselves.
- In `asm`, a branch or `j` shows the address it leads to, and a call shows the name of the
  function.
- `_start` clears the memory, gives variables their start values and calls `main`.
  `_multiply` and `_divide` are there only if they are needed. In these three `line` is 0
  and `stmt` is -1, except for the start values, which are statements of the kind `init`.

**Registers**

- gp always holds 0x21200, where the variables begin, and tp 0x20000, where the screen
  begins. sp starts at 0x21800, the end of the memory.
- Arguments arrive in a0 to a5, and a value is given back in a0. ra has the address to
  return to. A function leaves s0, s1 and sp as they were, except that `main` may change s0
  and s1. All other registers may be different after a call.
- `_multiply` and `_divide` take a0 and a1 and return through t0. `_divide` gives back the
  quotient in a0 and the remainder in a1.
