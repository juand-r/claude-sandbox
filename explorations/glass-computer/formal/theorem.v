// What is proved about the processor, as Verilog. prove.py has the proof.
//
// A clock cycle has two halves. In each of them all signals settle, and storage changes
// only as told by the settled signals:
//
//     clock  ____            ____________
//                |          |            |
//                |__________|            |_____
//                 clock_low    clock_high         (of the next cycle)
//
// clock_low    The logic has worked out what happens in this cycle. Here the circuit is
//              compared with the specification, spec.v. A store writes the RAM now.
// clock_high   The flip-flops have just taken their new values at the rising edge. Now
//              the chosen register is written, from latches that keep what they had.
//
// glass_cut is build/glass_netlist.v without its storage (cut.py): what the storage holds
// is an input, what it is told to do is an output. All inputs of the two modules here are
// free. So a claim holds for every state, reachable or not, for every instruction word
// and for all contents of registers and memories.
//
// Every output called wrong_... is a list of claims, one per bit: the claim is that the
// bit is 0 whatever the inputs are. "wrong" is all of them in one bit. The bits of
// "possible" are the opposite: each can be 1, so the claims that begin with "if" do say
// something.

`default_nettype none

// Pins of a program or table memory bank that opens this row, or none: {en, dis, ac, at}.
`define BANK_ON(row) {1'b1, 1'b0, ~(row), (row)}
`define BANK_OFF     {1'b0, 1'b1, 8'h00, 8'h00}
// The same for the RAM: {dis, ac, at}.
`define RAM_ON(row)  {1'b0, ~(row), (row)}

// At most one row is open: either dis is high, which closes all rows whatever the address
// lines do, or the address lines are the number of one row and its complement.
`define ONE_ROW(dis, ac, at) ((dis) || (ac) == ~(at))

module clock_low (
    input  wire          reset,
    input  wire [5:0]    key,
    // state in this cycle
    input  wire [31:2]   pc,
    input  wire [31:0]   now,
    input  wire [15:0]   tone_p, tone_c,
    input  wire          spk, halted, fault,
    input  wire [5:0]    k1, k2,
    input  wire [511:32] x,             // bit i of register r is x[32 * r + i]
    input  wire [36:0]   latches,       // left over from the last cycle
    // what is read
    input  wire [31:0]   ir,            // by the row of program memory that is open
    input  wire [63:0]   tab_word,      // by the open row of each of the two table banks
    input  wire [31:0]   ram_word,      // by the open row and word of the RAM

    // The right words are read.
    output reg  [287:0]  wrong_rom_pins,
    output reg  [35:0]   wrong_table_pins,
    output wire [24:0]   wrong_ram_read_pins,
    // State after the cycle: what the flip-flops and latches take.
    output wire [31:0]   wrong_pc, wrong_time,
    output wire [15:0]   wrong_tone_p, wrong_tone_c,
    output wire          wrong_spk, wrong_halted, wrong_fault,
    output wire [5:0]    wrong_k1, wrong_k2,
    output reg  [15:1]   wrong_reg_number,
    output wire [31:0]   wrong_reg_value,
    // The store to RAM.
    output reg  [31:0]   wrong_ram_we,
    output wire [16:0]   wrong_ram_write_row,
    output reg  [31:0]   wrong_ram_data,
    // Nothing else changes.
    output wire [108:0]  wrong_clock,
    output wire [36:0]   wrong_latch,
    output wire [511:32] wrong_registers,
    output wire [18:0]   wrong_rows,
    output wire [2:0]    wrong_pads,
    output wire [2:0]    wrong_names,

    output wire          wrong,
    output wire [10:0]   possible
);
    // --------------------------------------------------------- specification
    wire [11:0] rom_index;
    wire [4:0]  rs1_number, rs2_number, reg_number;
    wire        table_read, ram_read, reg_write;
    wire [8:0]  table_index;
    wire [10:0] ram_index;
    wire [3:0]  ram_write;
    wire [31:0] ram_data, reg_value, next_pc, next_now;
    wire [15:0] next_tone_p, next_tone_c;
    wire        next_spk, next_halted, next_fault, tick, stall, bad, stop, go;
    wire [5:0]  next_k1, next_k2;

    // Register 0 is always zero. Registers above 15 do not exist, so the words given for
    // them must not matter: they are the same bits here as for the register 16 below.
    wire [511:0] registers = {x, 32'd0};
    wire [31:0]  rs1 = registers >> 32 * rs1_number[3:0];
    wire [31:0]  rs2 = registers >> 32 * rs2_number[3:0];

    glass_spec spec (
        .reset(reset), .key(key), .pc({pc, 2'b00}), .now(now), .tone_p(tone_p), .tone_c(tone_c),
        .spk(spk), .k1(k1), .k2(k2), .halted(halted), .fault(fault),
        .rom_index(rom_index), .ir(ir),
        .rs1_number(rs1_number), .rs1(rs1), .rs2_number(rs2_number), .rs2(rs2),
        .table_read(table_read), .table_index(table_index),
        .table_word(table_index[8] ? tab_word[63:32] : tab_word[31:0]),
        .ram_read(ram_read), .ram_index(ram_index), .ram_word(ram_word),
        .ram_write(ram_write), .ram_data(ram_data),
        .reg_write(reg_write), .reg_number(reg_number), .reg_value(reg_value),
        .next_pc(next_pc), .next_now(next_now), .next_tone_p(next_tone_p),
        .next_tone_c(next_tone_c), .next_spk(next_spk), .next_k1(next_k1), .next_k2(next_k2),
        .next_halted(next_halted), .next_fault(next_fault),
        .tick(tick), .stall(stall), .bad(bad), .stop(stop), .go(go)
    );

    // --------------------------------------------------------------- circuit
    wire [287:0]  rom_pins;
    wire [35:0]   tab_pins;
    wire [16:0]   ram_row_pins;
    wire [7:0]    ram_ws_pins;
    wire [31:0]   ram_we_pins, ram_d_pins, ram_dn_pins;
    wire [511:32] word_lines;
    wire [31:2]   c_pc;
    wire [31:0]   c_time, c_reg_value;
    wire [15:0]   c_tone_p, c_tone_c;
    wire [5:0]    c_k1, c_k2;
    wire          c_spk, c_halted, c_fault, c_reg_write;
    wire [3:0]    c_reg_number;
    wire [36:0]   latch_open;
    wire          pad_spk, pad_halted, pad_fault, bus_go, bus_stall, bus_tick;

    glass_cut circuit (
        .\clk (1'b0), .\reset (reset), .\key[0] (key[0]), .\key[1] (key[1]), .\key[2] (key[2]),
        .\key[3] (key[3]), .\key[4] (key[4]), .\key[5] (key[5]),
        .\spk (pad_spk), .\halted (pad_halted), .\fault (pad_fault),
        .pc_held(pc), .time_held(now), .tone_p_held(tone_p), .tone_c_held(tone_c),
        .spk_held(spk), .k1_held(k1), .k2_held(k2), .halted_held(halted), .fault_held(fault),
        .pc_next(c_pc), .time_next(c_time), .tone_p_next(c_tone_p), .tone_c_next(c_tone_c),
        .spk_next(c_spk), .k1_next(c_k1), .k2_next(c_k2), .halted_next(c_halted), .fault_next(c_fault),
        .pc_clock(wrong_clock[29:0]), .time_clock(wrong_clock[61:30]), .tone_p_clock(wrong_clock[77:62]),
        .tone_c_clock(wrong_clock[93:78]), .k1_clock(wrong_clock[99:94]), .k2_clock(wrong_clock[105:100]),
        .spk_clock(wrong_clock[106]), .halted_clock(wrong_clock[107]), .fault_clock(wrong_clock[108]),
        .regs_data_held(latches[31:0]), .regs_number_held(latches[35:32]), .regs_allowed_held(latches[36]),
        .regs_data_after(c_reg_value), .regs_number_after(c_reg_number), .regs_allowed_after(c_reg_write),
        .regs_data_open(latch_open[31:0]), .regs_number_open(latch_open[35:32]), .regs_allowed_open(latch_open[36]),
        .regs_x_held(x), .regs_x_shown(x), .regs_x_open(word_lines),
        .rom_word({16{ir}}), .rom_pins(rom_pins), .tab_word(tab_word), .tab_pins(tab_pins),
        .ram_word(ram_word), .ram_row_pins(ram_row_pins), .ram_ws_pins(ram_ws_pins),
        .ram_we_pins(ram_we_pins), .ram_d_pins(ram_d_pins), .ram_dn_pins(ram_dn_pins),
        .bus_go(bus_go), .bus_stall(bus_stall), .bus_tick(bus_tick)
    );

    // ---------------------------------------------------------------- claims
    integer n, r, i;

    // Program memory: bank rom_index[11:8] opens row rom_index[7:0], the others are off.
    // Table memory: if a table word is needed, the same as for program memory.
    always @* begin
        for (n = 0; n < 16; n = n + 1)
            wrong_rom_pins[18*n +: 18] = rom_pins[18*n +: 18]
                ^ (rom_index[11:8] == n ? `BANK_ON(rom_index[7:0]) : `BANK_OFF);
        for (n = 0; n < 2; n = n + 1)
            wrong_table_pins[18*n +: 18] = {18{table_read}} & (tab_pins[18*n +: 18]
                ^ (table_index[8] == n ? `BANK_ON(table_index[7:0]) : `BANK_OFF));
    end
    // RAM: if a word is needed, its row is open and it alone is let through.
    wire [16:0] ram_row = `RAM_ON(ram_index[10:3]);
    assign wrong_ram_read_pins = {25{ram_read}} & ({ram_row_pins, ram_ws_pins}
                                                   ^ {ram_row, 8'd1 << ram_index[2:0]});

    assign wrong_pc     = {c_pc, 2'b00} ^ next_pc;      // the last two bits have no flip-flops
    assign wrong_time   = c_time ^ next_now;
    assign wrong_tone_p = c_tone_p ^ next_tone_p;
    assign wrong_tone_c = c_tone_c ^ next_tone_c;
    assign wrong_spk    = c_spk ^ next_spk;
    assign wrong_k1     = c_k1 ^ next_k1;
    assign wrong_k2     = c_k2 ^ next_k2;
    assign wrong_halted = c_halted ^ next_halted;
    assign wrong_fault  = c_fault ^ next_fault;

    // Register r is marked for writing exactly if the specification writes it, and if
    // it writes any, the value is right.
    always @*
        for (r = 1; r < 16; r = r + 1)
            wrong_reg_number[r] = (c_reg_write && c_reg_number == r) ^ (reg_write && reg_number == r);
    assign wrong_reg_value = {32{reg_write}} & (c_reg_value ^ reg_value);

    // RAM: write enable 4 * word + byte is up exactly for the bytes to be stored. If any
    // is, the row is right, and in these bytes one line of each pair carries the bit
    // and the other its opposite.
    always @*
        for (i = 0; i < 32; i = i + 1) begin
            wrong_ram_we[i] = ram_we_pins[i] ^ (ram_write[i % 4] && ram_index[2:0] == i / 4);
            wrong_ram_data[i] = ram_write[i / 8] && {ram_d_pins[i], ram_dn_pins[i]} != {ram_data[i], ~ram_data[i]};
        end
    assign wrong_ram_write_row = {17{ram_write != 0}} & (ram_row_pins ^ ram_row);

    // The clock pins of the flip-flops are low (wrong_clock is connected above). The
    // latches are open. All word lines are low, so no register bit can change.
    assign wrong_latch     = ~latch_open;
    assign wrong_registers = word_lines;

    // No memory block has more than one row open.
    genvar g;
    generate
        for (g = 0; g < 16; g = g + 1) begin : rom_rows
            assign wrong_rows[g] = !`ONE_ROW(rom_pins[18*g + 16], rom_pins[18*g + 8 +: 8], rom_pins[18*g +: 8]);
        end
        for (g = 0; g < 2; g = g + 1) begin : tab_rows
            assign wrong_rows[16 + g] = !`ONE_ROW(tab_pins[18*g + 16], tab_pins[18*g + 8 +: 8], tab_pins[18*g +: 8]);
        end
    endgenerate
    assign wrong_rows[18] = !`ONE_ROW(ram_row_pins[16], ram_row_pins[15:8], ram_row_pins[7:0]);

    // The pads show the state. Three nets have the values that section 2 of the
    // architecture gives them; stall only if nothing is wrong, because it is also high
    // for three illegal words that differ from wfi in their last two bits.
    assign wrong_pads  = {pad_spk, pad_halted, pad_fault} ^ {spk, halted, fault};
    assign wrong_names = {bus_go ^ go, (bus_stall ^ stall) && !bad, bus_tick ^ tick};

    assign wrong = |{wrong_rom_pins, wrong_table_pins, wrong_ram_read_pins, wrong_pc, wrong_time,
                     wrong_tone_p, wrong_tone_c, wrong_spk, wrong_halted, wrong_fault, wrong_k1,
                     wrong_k2, wrong_reg_number, wrong_reg_value, wrong_ram_we, wrong_ram_write_row,
                     wrong_ram_data, wrong_clock, wrong_latch, wrong_registers, wrong_rows,
                     wrong_pads, wrong_names};

    assign possible = {table_read && table_index[8], table_read && !table_index[8], ram_read,
                       ram_write, ram_write == 4'b1111, reg_write, stall, go};
endmodule


module clock_high (
    // Everything is free: state, pads, and what the memories deliver.
    input  wire          reset,
    input  wire [5:0]    key,
    input  wire [31:2]   pc,
    input  wire [31:0]   now,
    input  wire [15:0]   tone_p, tone_c,
    input  wire          spk, halted, fault,
    input  wire [5:0]    k1, k2,
    input  wire [511:32] x,             // what the registers hold when the half begins
    input  wire [511:32] shown,         // what they show while one of them is written
    input  wire [31:0]   data,          // the latches: value for the register,
    input  wire [3:0]    number,        // its number,
    input  wire          allowed,       // and whether there is anything to write
    input  wire [511:0]  rom_word,
    input  wire [63:0]   tab_word,
    input  wire [31:0]   ram_word,

    output wire [108:0]  wrong_clock,
    output wire [36:0]   wrong_latch,
    output reg  [511:32] wrong_registers,
    output wire [31:0]   wrong_ram_we,
    output wire [18:0]   wrong_rows,

    output wire          wrong
);
    wire [108:0]  clock;
    wire [511:32] x_after, x_clash;
    wire [287:0]  rom_pins;
    wire [35:0]   tab_pins;
    wire [16:0]   ram_row_pins;

    glass_cut circuit (
        .\clk (1'b1), .\reset (reset), .\key[0] (key[0]), .\key[1] (key[1]), .\key[2] (key[2]),
        .\key[3] (key[3]), .\key[4] (key[4]), .\key[5] (key[5]),
        .pc_held(pc), .time_held(now), .tone_p_held(tone_p), .tone_c_held(tone_c),
        .spk_held(spk), .k1_held(k1), .k2_held(k2), .halted_held(halted), .fault_held(fault),
        .pc_clock(clock[29:0]), .time_clock(clock[61:30]), .tone_p_clock(clock[77:62]),
        .tone_c_clock(clock[93:78]), .k1_clock(clock[99:94]), .k2_clock(clock[105:100]),
        .spk_clock(clock[106]), .halted_clock(clock[107]), .fault_clock(clock[108]),
        .regs_data_held(data), .regs_number_held(number), .regs_allowed_held(allowed),
        .regs_data_open(wrong_latch[31:0]), .regs_number_open(wrong_latch[35:32]),
        .regs_allowed_open(wrong_latch[36]),
        .regs_x_held(x), .regs_x_shown(shown),
        .regs_x_after(x_after), .regs_x_clash(x_clash),
        .rom_word(rom_word), .rom_pins(rom_pins), .tab_word(tab_word), .tab_pins(tab_pins),
        .ram_word(ram_word), .ram_row_pins(ram_row_pins), .ram_we_pins(wrong_ram_we)
    );

    // All clock pins are high. The latches are closed and the RAM is not written
    // (wrong_latch and wrong_ram_we are connected above).
    assign wrong_clock = ~clock;

    // The register with the latched number takes the latched value if that is allowed.
    // All other register bits stay as they are.
    integer r, i;
    always @*
        for (r = 1; r < 16; r = r + 1)
            for (i = 0; i < 32; i = i + 1)
                wrong_registers[32*r + i] = x_clash[32*r + i]
                    || x_after[32*r + i] != (allowed && number == r ? data[i] : x[32*r + i]);

    // No memory block has more than one row open.
    genvar g;
    generate
        for (g = 0; g < 16; g = g + 1) begin : rom_rows
            assign wrong_rows[g] = !`ONE_ROW(rom_pins[18*g + 16], rom_pins[18*g + 8 +: 8], rom_pins[18*g +: 8]);
        end
        for (g = 0; g < 2; g = g + 1) begin : tab_rows
            assign wrong_rows[16 + g] = !`ONE_ROW(tab_pins[18*g + 16], tab_pins[18*g + 8 +: 8], tab_pins[18*g +: 8]);
        end
    endgenerate
    assign wrong_rows[18] = !`ONE_ROW(ram_row_pins[16], ram_row_pins[15:8], ram_row_pins[7:0]);

    assign wrong = |{wrong_clock, wrong_latch, wrong_registers, wrong_ram_we, wrong_rows};
endmodule

`default_nettype wire
