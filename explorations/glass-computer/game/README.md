# PANES, the game of the Glass computer

Panes of coloured glass fall into a frame. `blocks.pane` is the whole program, written in
the language of `docs/LANGUAGE.md`. Its text is printed on the chip, so it is written to be read.

    node lang/cli.mjs game/blocks.pane                     writes build/blocks.json
    node tests/game/play.mjs OUT.png shot start 5 left turn drop 5 shot
                                                           plays and paints pictures of the screen

(The file is being worked on. The names below stay.)

## Names that others may read

| name | meaning |
|---|---|
| `COLS`, `ROWS` | 10 and 18, the size of the board in squares |
| `mode` | 0 title, 1 playing, 2 paused, 3 game over |
| `flash` | 1 while full rows are being taken out, about a third of a second. Then no piece falls, and the keys do nothing except start. Take `board` as it is only when `flash` is 0 |
| `board[row * 10 + column]` | 0 empty, else 1 + kind of the piece that settled there. Row 0 is the top |
| `kind`, `turns` | the falling piece, 0 to 6, and its quarter turns, 0 to 3 |
| `column`, `row` | the upper left corner of the piece's field of 4 by 4 squares. `column` can be negative |
| `next_kind` | the piece that comes next |
| `shapes[kind * 4 + turns]` | bit `r * 4 + c` is 1 if the piece has a square in row r, column c of its field |
| `score`, `lines`, `level` | `level` starts at 1 |
| `best` | the highest score since power on |

The program looks at the keys once per tick, 64 times a second. A key press must last at least
one tick to be seen for certain. Left and right repeat while they are held, 11 ticks after the
press and then every 3 ticks; turn, drop and start act once per press.
