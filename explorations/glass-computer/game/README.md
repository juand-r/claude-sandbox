# PANES, the game of the Glass computer

Pieces made of four coloured panes fall into a frame. You push them aside, turn them and drop
them. A row without a gap lights up and is taken out, and what lies above comes down. When there
is no room for the next piece, the game is over.

`blocks.pane` is the whole program, written in the language of `docs/LANGUAGE.md`. Its text is
printed on the chip, and its lines and comments appear in the answers to "why is this pixel
lit?". So it is written to be read. `autopilot.mjs` is the demo player, `record.mjs` records
games. Both explain themselves in their first lines. From about level 10 on the demo player
loses its head, like a person would, so that its games end after about five minutes.

An answer quotes a comment only up to its first comma, colon, semicolon or full stop. So these
words have to be true on their own. A comment at the end of the first line of a table is the
comment of the whole table.

## Build, play, test

In the folder `glass-computer`:

    node lang/cli.mjs game/blocks.pane            writes build/blocks.json
    node game/record.mjs                          records the games in tests/runs/ again

    node tests/game/play.mjs OUT.png shot start 5 left turn drop 5 shot
                                                  plays and paints pictures of the screen
    node tests/game/moments.mjs tests/game/shots/panes.png
                                                  the six pictures in tests/game/shots/

    node --test tests/game/rules.test.mjs         does the game keep to the rules below?
    node --test tests/game/limits.test.mjs        does it survive long games?
    node --test tests/game/autopilot.test.mjs     the demo player and the recorded games
    node --test tests/game/text.test.mjs          lines, comments, and the names below
    node tests/game/mutation.mjs 10               do the tests notice mistakes?

After every change build the game again. If the instructions or the tables have changed, record
the games again, too: a recording is only good for the program that it was made with.

## The rules

The program wakes up at every tick of the clock, 64 times a second. It looks at the keys, goes
on with the sound, and takes the game one step further. All times are counted in ticks.

| key | what it does |
|---|---|
| left, right | One square aside. If it is held, again after 11 ticks and then every 3 ticks. If both are down, the one that was pressed last counts. When it is let go, the other one goes on |
| down | While it is held, the piece falls one row every 3 ticks. For the next piece the key has to be pressed anew |
| turn | A quarter turn to the right. If there is no room, the piece also steps aside: 1 square to the right, 1 to the left, 2 to the right or 2 to the left, whatever fits first. If that does not help, it steps up by 1 row or by 2. If that does not help either, nothing happens. In an empty frame every turn succeeds |
| drop | The piece goes down as far as it can and settles at once |
| start | Begins a game, stops it, and lets it go on. While full rows are taken out, the stop waits until they are gone |

- **Pieces.** There are seven kinds. A bag holds one of each. They are taken out by chance, and
  an empty bag is filled again. The numbers for this come from the tick in which start was
  pressed, and from nothing else. No other key can change the order, neither before nor after.
- **A new piece** appears in column 3 and row 0. If it does not fit there, the game is over, and
  it stays where it was, beside the frame.
- **Falling.** The level says how many ticks a piece stays in a row, see the table below. A
  piece that has landed settles after as many ticks, but not before 20, also while the down key is
  held. Until then it can be moved and turned. This does not make the time longer, unless a turn
  lifts the piece, or it is moved over an edge, so that it falls once more.
- **Full rows** are white for 14 ticks. Then the columns come down, two every 2 ticks, from the
  middle to the sides. After 24 ticks, a third of a second and a little more, the next piece
  comes and the points are counted. In this time only the start key does something.
- **Points.** 10, 30, 60 or 100 for one, two, three or four rows at once, times the level. The
  score stops at 99999. The best score since power on stands below, and grows with the score when
  that is higher.
- **Levels.** After every 8 rows the next level begins, up to level 15. The points for the rows
  that lead to it are still counted with the old level.

| level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ticks in a row | 48 | 41 | 35 | 30 | 25 | 21 | 18 | 15 | 12 | 10 | 8 | 7 | 6 | 5 | 4 |
| seconds from the top until it has settled | 12.8 | 10.9 | 9.3 | 8.0 | 6.6 | 5.6 | 4.8 | 4.1 | 3.3 | 2.8 | 2.3 | 2.1 | 1.8 | 1.6 | 1.3 |

The order within a tick matters to somebody who wants to foresee the game: first the down key,
then left, right, turn and drop, and at last the piece falls if its time has come.

Two moments are special. When start is pressed on the title or after the end, the screen goes
dark, and `mode` becomes 1 one tick later. In that tick the program does not look at the keys.
And when start is pressed in a game, nothing else happens in that tick: a pause begins or ends,
and the game takes its next step in the first tick after the pause.

| sound | tones in hertz, with the ticks they last |
|---|---|
| a move | 181 for 2 |
| a turn | 262 for 2, 330 for 2 |
| a piece has landed | 116 for 2, 87 for 2 |
| one, two or three rows are full | 262, 330, 392 for 4 each, 523 for 8 |
| four rows are full | 262, 330, 392, 523 for 3 each, 659 for 9 |
| the next level | 392, 523, 659 for 5 each, 784 for 9 |
| the end | 392, 330, 294 for 8 each, 262 for 16 |

They are listed from the least to the most important one. A sound begins only if none that is as
important is playing. Even if one runs into the next, there is silence within a second. No tone is
shorter than 2 ticks, because the page looks at the tone once per picture, 60 times a second.

## Size and time

The game takes 1279 of the 4096 instructions, 944 of the 2048 bytes for tables and 296 of the
1536 bytes for variables. The stack needs at most 44 bytes.

A tick has 16384 clock cycles. The tests look for the ticks with the most work, with every piece
in every place. One in which a piece moves needs at most 5464 cycles. The slowest of all needs
13820: every key but start is pressed in the same moment, the piece falls to the bottom, and the
game is over. If the piece fills rows instead, it is 13117. So in none of these cases is the game
late. Only the title needs a tick and a half, once, when the power comes on. `rules.test.mjs` and
`text.test.mjs` print these numbers.

## Names that others may read

The demo player, the page and the tests look into the memory of the program. These names and
meanings stay as they are.

| name | meaning |
|---|---|
| `COLS`, `ROWS` | 10 and 18, the size of the board in squares |
| `mode` | 0 title, 1 playing, 2 paused, 3 game over |
| `flash` | 1 while full rows are being taken out. Then no piece falls, and `mode` is still 1 |
| `board[row * 10 + column]` | 0 empty, else 1 + kind of the piece that settled there. Row 0 is the top. Full rows are taken out in the tick in which the piece settles. The screen shows them as long as `flash` is 1, and `lines` counts them after that |
| `kind`, `turns` | the falling piece, 0 to 6, and its quarter turns, 0 to 3 |
| `column`, `row` | the upper left corner of the piece's field of 4 by 4 squares. `column` can be negative |
| `next_kind` | the piece that comes next |
| `shapes[kind * 4 + turns]` | bit `r * 4 + c` is 1 if the piece has a square in row r, column c of its field |
| `score`, `lines`, `level` | `level` starts at 1 |
| `best` | the highest score since power on, never less than `score` |

A key press must last at least one tick to be seen for certain.
