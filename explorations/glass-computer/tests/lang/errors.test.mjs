// What the compiler says about mistakes. Each row has a program with a mistake, the line
// that the message must name, and the message. They are written for beginners: they say
// what is wrong and what to do, in one line.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import test from "node:test";
import { compile, PaneError } from "../../lang/pane.mjs";
import { compareRuns } from "./compare.mjs";
import { randomProgram } from "./programs.mjs";

const MAIN = "fun main():\n    sleep()\n";

const INSIDE_MAIN = [
  ["x = 1 && 2", 1, 'write "and" instead of &&'],
  ["x = 1 || 2", 1, 'write "or" instead of ||'],
  ["x = !1", 1, 'write "not" instead of !'],
  ["if 1 === 2:\n    x = 1", 1, "write == instead of ==="],
  ["if 1 !== 2:\n    x = 1", 1, "write != instead of !=="],
  ["if 1 <> 2:\n    x = 1", 1, "write != instead of <>"],
  ["if 1 => 2:\n    x = 1", 1, "write >= instead of =>"],
  ["if 1 =< 2:\n    x = 1", 1, "write <= instead of =<"],
  ["x = 5 // 2", 1, "a comment starts with #, and a single / divides"],
  ["x = 2 ** 3", 1, "Pane has no ** for powers; multiply, or shift with << for powers of two"],
  ["x = 1\nx++", 2, "write += 1 instead of ++"],
  ["x = 1\nx--", 2, "write -= 1 instead of --"],
  ["x = 1\nx *= 2", 2, "of these signs Pane has only =, += and -=; write x = x * 2 instead of x *= 2"],
  ["x = 1\nx <<= 2", 2, "of these signs Pane has only =, += and -=; write x = x << 2 instead of x <<= 2"],
  ['x = "a"', 1, "Pane has no text, only numbers"],
  ["x = 1; y = 2", 1, "write one statement per line, without ;"],
  ["x = 1.5", 1, "Pane has only whole numbers"],
  ["x = 99999999999", 1, "99999999999 is too large; numbers go up to 2147483647"],
  ["x = 2147483648", 1, "2147483648 is too large; numbers go up to 2147483647"],
  ["x = 0x100000000", 1, "0x100000000 has more than 32 bits"],
  ["x = 0x1FFFFFFFF", 1, "0x1FFFFFFFF has more than 32 bits"],
  ["x = 12abc", 1, '"12abc" is neither a number nor a name; names start with a letter'],
  ["_x = 1", 1, '"_x": names start with a letter'],
  ["x = 0xG", 1, '"0xG" is neither a number nor a name; names start with a letter'],
  ["x = 1__0", 1, '"1__0" is neither a number nor a name; names start with a letter'],
  ["x = 10_", 1, '"10_" is neither a number nor a name; names start with a letter'],
  ["x = 0x_10", 1, '"0x_10" is neither a number nor a name; names start with a letter'],
  ["x = KEYS ? 1 : 2", 1, "Pane has no ? to choose between two values; write an if and an else block"],
  ["x = 1 if KEYS else 2", 1, "an if cannot stand inside a line; write an if and an else block"],
  ["piece.x = 3", 1, "a name cannot have a dot in it; write _ instead"],
  ["größe = 3", 1, "names are made of the letters a to z, digits and _, without ö"],
  ["x = 3 @ 4", 1, 'the character "@" has no meaning in Pane'],
  ["x = 3 × 4", 1, "write * instead of ×"],
  ["x = 3 \u2212 4", 1, "this is a printed dash; type the minus sign of the keyboard instead"],
  ["x =\u00A03", 1, "there is an invisible character here (U+00A0); delete it, and type a space if one is needed"],
  ["x = 3\n\u00A0   y = 4", 2, "there is an invisible character here (U+00A0); delete it, and type a space if one is needed"],
  ["if 1:\n    x = 1\n  y = 2", 3, "this line starts after 6 spaces, which fits no block above; 0, 4 or 8 would fit"],
  ["x = 1\n    y = 2", 2, "this line is indented further than the one above, but that one opens no block"],
  ["if 1\n    x = 1", 1, "a colon is missing at the end of the line"],
  ["if x = 1:\n    x = 1", 1, "to compare two values write ==; a single = gives a variable a value"],
  ["if 1:\nx = 1", 1, 'nothing belongs to this "if"; indent the lines that should'],
  ["if 1: x = 1", 1, "put what comes after the colon on the next line, indented"],
  ["else:\n    x = 1", 1, 'this "else" has no "if" above it with the same indentation'],
  ["elif 1:\n    x = 1", 1, 'this "elif" has no "if" above it with the same indentation'],
  ["if 1:\n    x = 1\nelse if 2:\n    x = 2", 3, 'write "elif" instead of "else if"'],
  ["if 1:\n    x = 1\nelse 5:\n    x = 2", 3, '"5" does not fit here; the line should end with a colon'],
  ["if 1:\n    x = 1\nelseif 2:\n    x = 2", 3, 'write "elif" instead of "elseif"'],
  ["for i = 0..5:\n    x = 1", 1, "a for loop looks like this: for i in 0..10:"],
  ["for i in 5:\n    x = 1", 1, "a for loop looks like this: for i in 0..10:"],
  ["for i in range(5):\n    x = 1", 1, "a for loop looks like this: for i in 0..10:"],
  ["for i in 0...5:\n    x = 1", 1, "write two dots, not three: for i in 0..10:"],
  ["for 5 in 0..5:\n    x = 1", 1, 'the name of a loop variable is missing before "5"'],
  ["for i in 5..0:\n    x = 1", 1, "a for loop counts up, so this one never runs; to count down use while"],
  ["while:\n    x = 1", 1, 'a value is missing before ":"'],
  ["while 1:\n    x = 1:", 2, "this line opens no block, leave out the colon"],
  ["break", 1, '"break" can stand only inside a while or for loop'],
  ["continue", 1, '"continue" can stand only inside a while or for loop'],
  ["var x = 1", 1, "var can stand only at the left margin; a local variable just gets a value: x = 0"],
  ["const x = 1", 1, '"const" can stand only at the left margin, outside functions'],
  ["pass", 1, "Pane has no pass; leave the block out"],
  ["let x = 1", 1, "a local variable just gets a value: x = 0"],
  ["int x = 1", 1, "a local variable just gets a value: x = 0"],
  ["x", 1, "this line does nothing; to give x a value write x = 1, to call it write x()"],
  ["x + 1", 1, 'after "x" there should be =, +=, -=, [ or (, not "+"'],
  ["5 = x", 1, 'a statement cannot start with "5"'],
  ["x == 1", 1, "a single = gives x a value; == only compares"],
  ["x, y = 1, 2", 1, "give a value to one variable at a time, each on a line of its own"],
  ["screen[0]", 1, "this line does nothing; to give an element of screen a value write screen[0] = 1"],
  ["screen[0] * 2", 1, 'after "screen[...]" there should be =, += or -=, not "*"'],
  ["x = ", 1, "a value is missing before the end of the line"],
  ["x = 1 2", 1, '"2" does not fit here; the statement was complete before it'],
  ["x = (1", 1, "a ) is missing before the end of the line"],
  ["x = 1)", 1, "there is a ) too many"],
  ["x = [1]", 1, 'a value is missing before "["'],
  ["x = 1 +", 1, "a value is missing before the end of the line"],
  ["x = +1", 1, "leave out this +, a number without a sign is positive"],
  ["x = * 2", 1, 'a value is missing before "*"'],
  ["x = 1 < 2 < 3", 1, "compare two values at a time: write a < b and b < c instead of a < b < c"],
  ["x = 1 + not 2", 1, 'put "not ..." in parentheses here'],
  ["x = if", 1, '"if" cannot be used as a value'],
  ["x[0 = 1", 1, 'a ] is missing before "="'],
  ["x = screen[1", 1, "a ] is missing before the end of the line"],
  ["sleep", 1, "this line does nothing; to give sleep a value write sleep = 1, to call it write sleep()"],
  ["sleep(", 1, "a value is missing before the end of the line"],
  ["return 1\nx = ", 2, "a value is missing before the end of the line"],
  ["halt() + 1", 1, '"+" does not fit here; the statement was complete before it'],
  ["x = 1\nif x:", 2, 'nothing belongs to this "if"; indent the lines that should'],
  ["x = y", 1, '"y" is not known here; give it a value first: y = 0'],
  ["x = 1\ny = xx", 2, '"xx" is not known here; give it a value first: xx = 0'],
  ["x = true", 1, "Pane has no true; write 1"],
  ["x = False", 1, "Pane has no false; write 0"],
  ["x += 1", 1, '"x" has no value yet; give it one first: x = 0'],
  ["if KEYS:\n    x = 1\ny = x", 3, '"x" may not have a value here; give it one before, on every way that leads to this line'],
  ["for i in 0..3:\n    sleep()\nx = i", 3, '"i" exists only inside its loop (line 2); keep the value in another variable if you need it later'],
  ["for i in 0..3:\n    i = 1", 2, '"i" is the loop variable of line 2 and cannot be changed inside the loop; use while if you need that'],
  ["for i in 0..3:\n    for i in 0..2:\n        sleep()", 2, '"i" is already the loop variable of line 2, which is still running; choose another name'],
  ["i = 1\nfor i in 0..3:\n    sleep()", 2, '"i" is a loop variable in line 3 and another variable in line 2; use two different names'],
  ["KEYS = 1", 1, "KEYS can only be read"],
  ["TIME += 1", 1, "TIME can only be read"],
  ["screen = 1", 1, "screen is an array; say which element, for example screen[0]"],
  ["x = screen", 1, "screen is an array; say which element, for example screen[0]"],
  ["sleep = 1", 1, '"sleep" is built in; choose another name for the variable'],
  ["a[0] = 1", 1, '"a" is not known here; declare it at the left margin, for example: var a bytes[10]'],
  ["x = screen[1][2]", 1, "an array has only one index; for rows and columns write screen[row * WIDTH + column]"],
  ["x = screen[1, 2]", 1, "an array has only one index; for rows and columns write screen[row * WIDTH + column]"],
  ["screen[1][2] = 0", 1, "an array has only one index; for rows and columns write screen[row * WIDTH + column]"],
  ["if 1:\n    x = 1\n     y = 1", 3, "this line is indented further than the one above, but that one opens no block"],
  ["f()", 1, 'there is no function "f"; write one: fun f(...):'],
  ["x = min(1, 2)", 1, 'there is no function "min"; write one: fun min(...):'],
  ["x = sleep()", 1, "sleep gives no value back, so it can only be called on a line of its own"],
  ["screen(1)", 1, "screen is an array, not a function; its elements are written screen[0]"],
  ["x = 5 / 0", 1, "this divides by 0"],
  ["x = KEYS % (2 - 2)", 1, "this divides by 0"],
  ["x = KEYS << 32", 1, "a number has 32 bits, so the distance of a shift must be 0 to 31, not 32"],
  ["x = 1 >> -1", 1, "a number has 32 bits, so the distance of a shift must be 0 to 31, not -1"],
  ["x = screen[2304]", 1, "screen has 2304 elements, numbered 0 to 2303; there is no screen[2304]"],
  ["screen[-1] = 0", 1, "screen has 2304 elements, numbered 0 to 2303; there is no screen[-1]"],
  ["x = -2147483649", 1, "2147483649 is too large; numbers go up to 2147483647"],
];

const WHOLE_FILES = [
  ["fun main() {\n}\n", 1, "a block is marked by indentation, not by { }"],
  ["fun main():\n\tx = 1\n", 2, "indent with spaces, not with tabs"],
  ["  var x\n", 1, "this line is indented, but it belongs to no block; start it at the left margin"],
  ["x = 1\n", 1, "only const, var, table and fun can stand at the left margin; indent this line to put it into a function"],
  ["def main():\n", 1, "a function starts with the word fun"],
  ["const = 5\n", 1, 'the name of a constant is missing before "="'],
  ["const A\n", 1, "a constant needs a value: const A = 10"],
  ["const A = 5 6\n", 1, '"6" does not fit here; the statement was complete before it'],
  ["var if\n", 1, '"if" has a fixed meaning in Pane and cannot be the name of a variable'],
  ["var a[10]\n", 1, "say how large an element is: var a bytes[10], halves[10] or words[10]"],
  ["var a bytes\n", 1, "say how many elements the array has: var a bytes[10]"],
  ["var a bytes[10\n", 1, "a ] is missing before the end of the line"],
  ["var a bytes[10] = 0\n", 1, "an array starts with zeros; fill it in a function, or make it a table if it never changes"],
  ["var a, b\n", 1, "declare one variable per line"],
  ["var a ints[10]\n", 1, "say how large an element is: var a bytes[10], halves[10] or words[10]"],
  ["var a b\n", 1, '"b" does not fit here; the statement was complete before it'],
  ["table t = 1, 2\n", 1, "say how large the numbers are: table t bytes = 1, 2, 3 (or halves, or words)"],
  ["table t bytes\n", 1, "a table needs its numbers: table t bytes = 1, 2, 3"],
  ["table t bytes[3] = 1, 2, 3\n", 1, "a table is as long as its list; write table t bytes = 1, 2, 3"],
  ["table t bytes = 1, 2,\n", 1, "the line ends with a comma, but nothing follows"],
  ["table t bytes = 1, 2,\n" + MAIN, 1, "the list ends with a comma, but no number follows"],
  ["table t bytes = 0, 255, 256\n" + MAIN, 1, "256 does not fit into bytes, which hold 0 to 255"],
  ["table t halves = 0, 65535, 65536\n" + MAIN, 1, "65536 does not fit into halves, which hold 0 to 65535"],
  ["table t bytes = 1,\n    -1\n" + MAIN, 2, "-1 does not fit into bytes, which hold 0 to 255"],
  ["fun main:\n    x = 1\n", 1, "write the parameters in ( ), also if there are none: fun main():"],
  ["fun main()\n    x = 1\n", 1, "a colon is missing at the end of the line"],
  ["fun main():\nx = 1\n", 1, 'nothing belongs to this "fun"; indent the lines that should'],
  ["fun main(): x = 1\n", 1, "put what comes after the colon on the next line, indented"],
  ["fun f(a, b, c, d, e, f, g):\n    a = 1\nfun main():\n    f(1)\n", 1, "f has 7 parameters; 6 is the most a function can have"],
  ["fun f(a, a):\n    a = 1\n" + MAIN, 1, 'there are two parameters called "a"'],
  ["fun f(a:\n    a = 1\n", 1, 'a ) is missing before ":"'],
  ["fun f(1):\n    a = 1\n", 1, 'the name of a parameter is missing before "1"'],
  ["const A = B\nconst B = 1\n" + MAIN, 1, '"B" is declared only further down, in line 2; move that line up'],
  ["const A = C\n" + MAIN, 1, '"C" is not known here; declare it above: const C = 1'],
  ["const A = f()\n" + MAIN, 1, "only numbers and constants can stand here, no function calls"],
  ["var v\nconst A = v\n" + MAIN, 2, 'only numbers and constants can stand here, and "v" is a global variable'],
  ["var v bytes[3]\nconst A = v[0]\n" + MAIN, 2, "only numbers and constants can stand here, no elements of arrays or tables"],
  ["const N = 3\nconst N = 4\n" + MAIN, 2, '"N" is already declared in line 1; choose another name'],
  ["var screen\n" + MAIN, 1, '"screen" is built in; choose another name'],
  ["var a bytes[0]\n" + MAIN, 1, "a would have 0 elements; an array needs at least one"],
  ["var a bytes[2000]\n" + MAIN, 1, "there is no room for a: variables and arrays together can have 1536 bytes, and with a they need 2000"],
  ["var a words[300]\nvar b words[100]\n" + MAIN, 2, "there is no room for b: variables and arrays together can have 1536 bytes, and with b they need 1600"],
  ["var x\n", 1, "the program needs a function called main, where it starts: fun main():"],
  ["", 1, "the program needs a function called main, where it starts: fun main():"],
  ["fun main(a):\n    a = 1\n", 1, "main cannot have parameters, because nothing calls it with values"],
  ["const main = 1\n", 1, "the program needs a function called main, where it starts: fun main():"],
  ["fun start():\n    sleep()\n", 1, "the program needs a function called main, where it starts: fun main():"],
  ["var score\nfun main():\n    x = scroe\n", 3, '"scroe" is not known here; did you mean "score"?'],
  ["var i\nfun main():\n    for i in 0..3:\n        sleep()\n", 3, '"i" is a global variable; choose another name for the loop variable'],
  ["var i\nfun f(i):\n    sleep()\nfun main():\n    f(1)\n", 2, 'the parameter "i" has the name of a global variable (line 1); choose another name'],
  ["fun f(KEYS):\n    sleep()\nfun main():\n    f(1)\n", 1, 'the parameter "KEYS" has the name of something built in; choose another name'],
  ["const N = 3\nfun main():\n    N = 4\n", 3, "N is a constant and cannot be changed; declare it with var if it has to change"],
  ["table t bytes = 1\nfun main():\n    t = 1\n", 3, "t is a table, and tables cannot be changed"],
  ["table t bytes = 1\nfun main():\n    t[0] = 1\n", 3, "t is a table, and tables cannot be changed; make it a var if it has to change"],
  ["var v\nfun main():\n    v[0] = 1\n", 3, "v is a single number and has no elements"],
  ["var v\nfun main():\n    x = v[0]\n", 3, "v is a single number and has no elements"],
  ["fun f():\n    sleep()\nfun main():\n    f = 1\n", 4, '"f" is a function; choose another name for the variable'],
  ["fun f():\n    sleep()\nfun main():\n    x = f\n", 4, "f is a function; to call it write f()"],
  ["fun f():\n    sleep()\nfun main():\n    x = f[1]\n", 4, "f is a function; call it with ( ), not with [ ]"],
  ["var a bytes[10][20]\n" + MAIN, 1, "an array has only one index; for rows and columns write a[row * WIDTH + column]"],
  ["fun f():\n    x = 1\nfun main():\n    y = x\n", 4, '"x" is a local variable of f; to use it in several functions, declare it at the left margin: var x'],
  ["var Score\nfun main():\n    x = score\n", 3, '"score" is not known here; did you mean "Score"?'],
  ["var line\nfun main():\n    x = lin\n", 3, '"lin" is not known here; did you mean "line"?'],
  ["var row\nfun main():\n    x = roow\n", 3, '"roow" is not known here; did you mean "row"?'],
  ["var row\nfun main():\n    x = bow\n", 3, '"bow" is not known here; did you mean "row"?'],
  ["var row\nfun main():\n    x = bot\n", 3, '"bot" is not known here; give it a value first: bot = 0'],
  ["fun draw():\n    sleep()\nfun main():\n    drew()\n", 4, 'there is no function "drew"; did you mean "draw"?'],
  ["fun f(a):\n    sleep()\nfun main():\n    f()\n", 4, "f needs 1 value (a), but gets 0"],
  ["fun f(a, b):\n    sleep()\nfun main():\n    f(1)\n", 4, "f needs 2 values (a, b), but gets 1"],
  ["fun f():\n    sleep()\nfun main():\n    f(1)\n", 4, "f takes no values, but gets 1"],
  ["fun f():\n    sleep()\nfun main():\n    x = f()\n", 4, "f gives no value back, so it can only be called on a line of its own"],
  ["var v\nfun main():\n    v()\n", 3, "v is a global variable, not a function"],
  ["var v bytes[3]\nfun main():\n    v(1)\n", 3, "v is an array, not a function; its elements are written v[0]"],
  ["fun f():\n    if KEYS:\n        return 1\nfun main():\n    f()\n", 1, "f gives a value back in line 3, but it can also reach its end without one; add a return with a value there"],
  ["fun f():\n    if KEYS:\n        return 1\n    return\nfun main():\n    f()\n", 4, "f gives a value back in line 3, so this return needs a value too"],
  ["var a bytes[1]\nfun main():\n    a[1] = 0\n", 3, "a has one element, number 0; there is no a[1]"],
  ["table t words = " + "1, ".repeat(512) + "1\n" + MAIN, 1, "there is no room for t: tables together can have 2048 bytes, and with t they need 2052"],
];

function check(source, line, message) {
  assert.throws(() => compile(source), error => {
    assert.ok(error instanceof PaneError, `not a PaneError: ${error.stack}`);
    assert.equal(error.text, message);
    assert.equal(error.line, line, `line of "${message}"`);
    assert.equal(error.message, `line ${line}: ${message}`);
    assert.ok(!message.includes("\n"));
    return true;
  }, `no error in ${JSON.stringify(source)}`);
}

test(`${INSIDE_MAIN.length} mistakes inside a function`, () => {
  for (const [text, line, message] of INSIDE_MAIN) check(`fun main():\n    ${text.replaceAll("\n", "\n    ")}\n`, line + 1, message);
});

test(`${WHOLE_FILES.length} mistakes in declarations and between functions`, () => {
  for (const [source, line, message] of WHOLE_FILES) check(source, line, message);
});

test("what other programs leave in a file does no harm", () => {
  const { debug } = compile("\uFEFFfun main():\r\n    x = 1 \t \r\n\r\n\t \r\n    halt()  # done\t\r\n");
  assert.deepEqual(debug.stmts.map(({ line, text, doc }) => [line, text, doc]), [[2, "x = 1", ""], [5, "halt()", "done"]]);
});

test("a program that is too long, or needs too much memory", () => {
  const long = "fun main():\n" + "    screen[KEYS] = KEYS\n".repeat(1100);
  check(long, 1, "the program is too long: up to main it has 6611 instructions, and the program memory holds 4096");
  const full = "var a bytes[1536]\nfun f():\n    a[0] = 1\nfun main():\n    f()\n";
  check(full, 4, "the variables take 1536 bytes and the deepest chain of calls needs 4 more, but there are only 1536; make an array smaller");
  compile(full.replace("1536", "1532"));
  const names = Array.from({ length: 400 }, (_, i) => `v${i}`);
  const many = `var out\nfun main():\n${names.map(name => `    ${name} = KEYS\n`).join("")}${names.map(name => `    out += ${name}\n`).join("")}`;
  check(many, 2, "the variables take 4 bytes and the deepest chain of calls needs 1564 more, but there are only 1536; use fewer local variables");
});

test("the number of blocks inside each other has a limit", () => {
  for (const opening of ["if KEYS:", "while KEYS:"]) {
    const nested = blocks => ["fun main():", ...Array.from({ length: blocks - 1 }, () => opening), "sleep()"].map((line, i) => " ".repeat(i) + line).join("\n");
    compile(nested(100));
    check(nested(101), 102, "more than 100 blocks stand inside each other here; put some of them into a function of their own");
    check(nested(3000), 102, "more than 100 blocks stand inside each other here; put some of them into a function of their own");
  }
});

test("the number of functions has a limit", () => {
  // Each one calls the next one, and there is one more, main.
  const chain = functions => `fun main():\n    f1()\n${Array.from({ length: functions - 1 }, (_, i) => `fun f${i + 1}():\n    ${i + 2 < functions ? `f${i + 2}()` : "sleep()"}\n`).join("")}`;
  compile(chain(380));
  check(chain(500), 1, "the variables take 0 bytes and the deepest chain of calls needs 1996 more, but there are only 1536; use fewer local variables");
  for (const many of [501, 5000]) check(chain(many), 1001, "a program can have up to 500 functions, and this is one more");
});

test("the size of an expression has a limit", () => {
  const nested = n => `fun main():\n    x = ${"(".repeat(n)}1${")".repeat(n)}\n`;
  compile(nested(99));
  check(nested(100), 2, "this expression has too many parts inside parts; work some of them out in lines of their own");
  for (const long of [n => `x${" + x".repeat(n)}`, n => `${"- ".repeat(n)}x`, n => `${"not ".repeat(n)}x`, n => `x${" and x".repeat(n)}`]) {
    const program = n => `fun main():\n    x = 1\n    x = ${long(n)}\n    x = ${long(n)}\n`;
    compile(program(300));
    check(program(301), 3, "this expression has more than 300 operators; work some parts out in lines of their own");
    check(program(20_000), 3, "this expression has more than 300 operators; work some parts out in lines of their own");
  }
});

test("a damaged program compiles and still means the same, or gives a proper message", t => {
  const folder = new URL("../../lang/examples/", import.meta.url);
  const originals = [
    ...readdirSync(folder).map(file => readFileSync(new URL(file, folder), "utf8")),
    ...Array.from({ length: 40 }, (_, seed) => randomProgram(9000 + seed).source),
  ];
  let state = 1;
  const below = n => (state = Math.imul(state, 48271) >>> 0) % n;             // a simple generator is random enough here
  const pick = list => list[below(list.length)];
  const PIECES = [" ", "    ", "\n", "(", ")", "[", "]", ":", ",", "..", "=", "==", "-", "+", "~", "not ", "and ", "0", "1", "-1", "2147483648",
    "x", "i", "screen", "KEYS", "return ", "if ", "else:", "for i in 0..3:", "while 1:", "break", "var ", "fun ", "const ", "#", "\t", "?", "0x", "$"];
  const damage = source => {
    const at = below(source.length + 1), lines = source.split("\n"), line = below(lines.length);
    switch (below(5)) {
      case 0: return source.slice(0, at) + source.slice(at + 1 + below(4));
      case 1: return source.slice(0, at) + pick(PIECES) + source.slice(at);
      case 2: return lines.toSpliced(line, 1).join("\n");
      case 3: return lines.toSpliced(below(lines.length), 0, lines[line]).join("\n");
      default: return lines.toSpliced(line, 1, pick(["    ", "  ", ""]) + lines[line].replace(/^ {0,4}/, "")).join("\n");
    }
  };
  const ends = {};
  for (let n = 0; n < 4000; n++) {
    let source = pick(originals);
    for (let k = 1 + below(2); k > 0; k--) source = damage(source);
    let end;
    try {
      const { difference, why } = compareRuns(source, { checked: true, maxSteps: 3000, ticks: 2 });
      assert.equal(difference, null, `${difference}\n${source}`);
      end = `compiled, ${why}`;
    } catch (error) {
      if (!(error instanceof PaneError)) throw new Error(`the compiler failed on\n${source}`, { cause: error });
      assert.ok(error.line >= 1 && error.line <= source.split("\n").length, `line ${error.line} does not exist`);
      end = "refused";
    }
    ends[end] = (ends[end] ?? 0) + 1;
  }
  t.diagnostic(JSON.stringify(ends));
  assert.ok(ends.refused > 1000 && ends["compiled, main"] > 200);
});
