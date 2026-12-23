# The guided dive

A button on the page starts a single camera movement from the whole chip down to
one transistor and back, with a caption at each stop. It takes about ninety
seconds and can be left at any moment by touching anything. The dive uses the
live machine: whatever the game is doing is what the viewer sees.

## Places

The dive and the why answers share one way to name a place. The page turns a
place into a rectangle on the die and a sensible zoom.

    { "whole": true }
    { "unit": "adder" }                       a unit of the processor
    { "unit": "adder", "bit": 3 }             the gates of one bit of a unit
    { "pixel": [x, y] }                       a pixel of the screen
    { "ram": byteAddress, "bit": n }          a memory cell
    { "variable": "column" }                  the memory cells of a variable
    { "instruction": index }                  a row of the program memory
    { "function": "try_move" }                all rows of a function
    { "register": n, "bit": k or null }
    { "cell": "adder.fa[3].xor1" }            one gate
    { "transistor": ["cell name", n] }        one transistor of a gate
    { "net": "adder.carry[5]" }
    { "pad": "key[0]" }

## Stops

Captions are at most two short sentences. Numbers in braces are filled in from
the data. Time is the machine rate in clock cycles per second.

| # | place | time | caption |
|---|---|---|---|
| 1 | whole chip | real time | This is one computer chip, {die width} millimetres across. The game runs on it, and you see all of it at work. |
| 2 | the falling piece on the screen | real time | The screen is made of memory. Every pixel lies on top of the two memory cells that hold it. |
| 3 | one lit pixel of the piece | real time | One pixel: a teal stripe and an amber stripe. Each stripe is one bit. |
| 4 | the memory cell under a stripe | real time | Under the stripe lie six transistors. Four lean against each other in pairs and hold the bit, two let it in and out. |
| 5 | the program memory | real time | This is the program. Each row is one instruction, {n instructions} in all. The rows that light up are being carried out. |
| 6 | the function that moves the piece | 8 per second | Close enough to read. The source line is printed over the instructions made from it. |
| 7 | one instruction: `column = column - 1` | 1 per second | Thirty-two places. A transistor is a one, a gap is a zero. |
| 8 | the processor | 1 per second | The instruction arrives here. Each clock cycle sends one wave through these gates, and that is one instruction. |
| 9 | the register file | slow motion | Fifteen numbers of 32 bits, one column each. In one cycle two can be read and one written. |
| 10 | the adder | slow motion | The adder. Watch the carry climb from bit to bit, as when you add on paper. |
| 11 | one bit of the adder | slow motion | One bit of the sum: two XOR gates and three NAND gates. |
| 12 | one NAND gate | slow motion | One gate, four transistors. Its output is low only when both inputs are high. |
| 13 | one transistor | slow motion | One transistor: a switch, {gate length} micrometres long. The chip is {n transistors} of them and the wires between them. |
| 14 | whole chip, in one movement of about seven seconds, time speeding up on the way | to real time | (no caption until the end) All of it, again, at one million clock cycles per second. |

Stop 10 waits for an instruction that uses the adder with a long carry, so that
there is something to see. Stop 7 uses the line in the game that moves the piece
to the left; if the program has been edited and has no such line, any line that
changes a variable.

A caption appears a little before the camera arrives. After the last stop the page asks: the ring
comes back to a lit pixel of the falling piece, with the words "Why is this lit?".
