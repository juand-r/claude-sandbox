// The storage cells and memory blocks of the chip with the storage taken out. What a
// cell holds comes in through a port, what it will hold and what it is told to do go
// out. cut.py puts these modules in place of the ones in build/glass_netlist.v; the
// ports of the circuit come first and are the same.
//
// Everything is meant for one half of a clock cycle, after all signals have settled.

// Flip-flop. It takes "next" when "clock" rises.
module DFF(input wire D, CK, output wire Q, QN,
           input wire held, output wire next, clock);
    assign Q = held, QN = ~held;
    assign next = D, clock = CK;
endmodule

// Latch. "after" is what it holds at the end of this half of the cycle.
module LAT(input wire D, G, output wire Q, QN,
           input wire held, output wire after, open);
    assign Q = G ? D : held, QN = ~Q;
    assign after = Q, open = G;
endmodule

// Register bit. It takes W while its word line WL is high. The write lines have to be
// opposites then; "clash" says that they are not. The bit that it shows on the read lines
// is an input of its own, because it changes while the bit is being written.
module REGBIT(input wire WL, RA, RB, W, WN, output wire BA, BB,
              input wire held, shown, output wire after, clash, open);
    assign BA = ~(RA & shown), BB = ~(RB & shown);
    assign after = WL ? W : held;
    assign clash = WL & ~(W ^ WN);
    assign open = WL;
endmodule

// A bank of program or table memory. "word" is what its open rows put on the lines;
// a bank that is switched off leaves the lines alone. blocks.py shows from the
// transistors which row is open for which pins.
module ROM(input wire [7:0] at, ac, input wire dis, en, output wire [31:0] gbl,
           input wire [31:0] word, output wire [17:0] pins);
    assign gbl = en & ~dis ? ~word : 32'hFFFFFFFF;
    assign pins = {en, dis, ac, at};
endmodule

// The RAM, the same way. The lines stay high if no word of the row is chosen, or if all
// rows are closed and nothing is written. Otherwise they show "word", which can be anything.
module RAM(input wire [7:0] at, ac, input wire dis, input wire [7:0] ws,
           input wire [31:0] we, d, dn, output wire [31:0] rdl,
           input wire [31:0] word, output wire [16:0] row_pins, output wire [7:0] ws_pins,
           output wire [31:0] we_pins, d_pins, dn_pins);
    assign rdl = ws == 0 | dis & we == 0 ? 32'hFFFFFFFF : ~word;
    assign row_pins = {dis, ac, at};
    assign ws_pins = ws, we_pins = we, d_pins = d, dn_pins = dn;
endmodule
