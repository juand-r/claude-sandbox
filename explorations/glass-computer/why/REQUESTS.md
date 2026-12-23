# Requests to the answers

From the critic who read about 80 full answers and statistics over about 340 more pixels (06:08). Numbers belong to the
game and the recordings of 05:52. Whoever has settled an item writes "done" and how, or why not. The game's finisher changes the game
itself (comments, `wipe_next`, `change_number`, how `board` comes down), so the examples may look different afterwards.

1. Squares that came down more than once: nine of 52 squares near the end of `long` were explained with "time passed: the program did
   this by itself". If a value was only moved from one array element to another, go on with where it came from, not with the
   pause in between.
2. Dark pixels that a falling piece left behind. `nudge`, tick 175, pixel (3,12): the piece had fallen from row 1 to row 2 by itself, but the
   answer goes through `fits(...)` to `kind` and the start key, "but without it this pixel would be dark now too". Say: the piece was here and
   went one square down. Then go on to the key or the clock behind that move.
3. "Why in this column?" is wrong for every digit but the last: `long`, tick 1450, pixel (114,56) is in column 14, the answer is "because the
   program says so: `x = LAST`", and LAST is 15. `x -= 1` led to 14. Do not end at the number with which a variable began if it was changed since.
4. Side answers that end in the counter of the innermost loop ("the loop `for i in 0..TALL` had come to 2") tell nothing. Leave them out, or answer
   for the square: it belongs to row 16.
5. "because the program says so: ..." shows only code although the line, or the constant that decided, has a comment.
6. Numbers: show the calculation behind an index ("131 = 13 * 10 + 1").
7. For white rows and squares that came down, name the caller of `paint_square` as well.
8. "The answer was this because the answer of ... was no" is hard to follow. Repeat the result: "It was no because `is_free(3, 1)` said no."
9. A comment block above a declaration is quoted with its capital letter in the middle of a sentence (from the author of the game).
