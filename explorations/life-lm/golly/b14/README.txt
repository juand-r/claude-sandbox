life-lm in Golly
================

machine.rle is a Game of Life pattern (40,998 x 39,343 cells, 282,224 live cells) that runs a
128-unit binary threshold network trained to write text one character at a time. It writes 6 stories at
once, each starting from its own prompt. Every story gets one new character every 362,940 generations.

To run it:
  1. Open machine.rle in Golly (File > Open Pattern). Leave it at generation 0.
  2. Run life_lm.lua (File > Run Script, or drag it onto Golly's window). It asks how many characters each
     story should get. Press Escape to stop early.

The script sets the algorithm to HashLife and steps the pattern 65,536 generations at a time. After each
step it reads the bus, checks every frame against the network computed from the weights in machine_data.lua,
and stops with an error if a frame differs. The status bar shows the latest story; the text goes to
golly_text.txt in this folder.

Speed depends on HashLife's memory. In Golly's Preferences (Control), a maximum memory of a few GB for the
hash-based algorithms helps.

The first characters of each story, as the network computes them (the machine must write the same):
  [once upon a time], there was a zittl wen w  e a nw aod do
  [once upon a time, there was a ]little aay  a idww     w e  ament  o  wn
  [one day, ]a wi a ad wo e iow wi e   nn  a n w  w e
  [one day, a little girl named lily ] ated ma wd   w e  ament  o  wni se o o 
  [lily] dad wa a na io d wa wan meeny wa w d d 
  [lily and ben ]wanmea to ti e me ont  e nn w   e te cen
