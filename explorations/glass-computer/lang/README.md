# The compiler of the language Pane

`docs/LANGUAGE.md` describes the language, `examples/` has programs. The compiler is made
of plain ES modules without dependencies, for node and for browsers. `web/build.mjs` can
join them into the page, but it knows only the plain forms of `import` and `export`.

    import { compile, PaneError } from "./pane.mjs";
    const image = compile(source, { name: "ball" });       // docs/ARCHITECTURE.md, section 7.1

If the program has a mistake, `compile` throws a `PaneError`. Its `line` counts from 1,
`message` is one line for the person who wrote the program and begins with "line 3: ",
`text` is the same without the line.

    node lang/cli.mjs lang/examples/ball.pane              writes build/ball.json
    node lang/cli.mjs lang/examples/ball.pane --list       and prints the instructions next to their source lines

Checked mode (`compile(source, { checked: true })`, or `--checked`) adds a test of every
array index and, in functions that call themselves, of the stack. If something is wrong,
the machine stops at an `ebreak`, and `image.debug.line[pc / 4]` is the line.

| file | what |
|---|---|
| `pane.mjs` | `compile`: puts the parts together, addresses, debug information |
| `syntax.mjs` | text to syntax tree (`parse`), and the messages about it |
| `check.mjs` | what the names mean, constants, addresses, all other messages |
| `generate.mjs` | tree to instructions with as many registers as they like |
| `registers.mjs` | finds real registers and stack slots, and says where every variable is |
| `frames.mjs` | room on the stack, short jumps, branches that lead far |
| `runtime.mjs` | multiplying and dividing |
| `target.mjs` | memory map, registers, instructions as words and as text |
| `cli.mjs` | the command line |

## Tests

    node --test --test-concurrency=1 tests/lang/*.test.mjs      all of them, about four minutes
    node tests/lang/random.mjs 5000 500 --trace                 500 more random programs, from number 5000 on
    node tests/lang/random.mjs 5017                             one of them, and its text
    node tests/lang/mutation.mjs 150                            do the tests notice small changes in the compiler? 20 minutes

They need the GNU assembler (`riscv64-unknown-elf-as`) and playwright with Chromium. Most
of them run a program twice, compiled on engine E and in an interpreter that shares only
the parser with the compiler (`tests/lang/interp.mjs`), and compare. `game.test.mjs` does this
with `game/blocks.pane` while the demo player of `game/autopilot.mjs` plays it.

## What the compiler records

For people who work on the page and on the why engine. `docs/ARCHITECTURE.md`, section
7.1, has the format. `tests/lang/compare.mjs` compares nearly all of this with what the
machine does while random programs run.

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
  the test goes there or to one other place, where the program goes on if the condition is
  false.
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
  and s1. The compiler knows which of the other registers a function changes. A caller
  keeps values in the rest over the call.
- `_multiply` and `_divide` take a0 and a1 and return through t0. `_divide` gives back the
  quotient in a0 and the remainder in a1.
