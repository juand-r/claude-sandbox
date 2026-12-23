// What the Glass machine has to do in one clock cycle.
//
// Written from two texts only, before any file of the circuit was opened:
//   [G]  docs/ARCHITECTURE.md, section 2, "The machine as the programmer sees it"
//   [R]  The RISC-V Instruction Set Manual, Volume I: Unprivileged ISA, release
//        20250508, chapters "RV32I", "RV32E" and "RV32/64G Instruction Set Listings"
// prove.py compares the circuit with this file.
//
// glass_spec is a pure calculation: the state during the cycle goes in, the state
// after the rising clock edge that ends the cycle comes out. Registers and memories
// are outside. The module names the words it needs and gets them as inputs.
// glass_machine, at the end, adds registers and memories and makes a whole machine
// that can run programs.

`default_nettype none

module glass_spec (
    // pads
    input  wire        reset,
    input  wire [5:0]  key,
    // state during the cycle
    input  wire [31:0] pc,            // always a multiple of four
    input  wire [31:0] now,           // "time" in [G]; that word is reserved in Verilog
    input  wire [15:0] tone_p,
    input  wire [15:0] tone_c,
    input  wire        spk,
    input  wire [5:0]  k1,
    input  wire [5:0]  k2,
    input  wire        halted,
    input  wire        fault,

    // words the machine reads, and where they come from
    output wire [11:0] rom_index,
    input  wire [31:0] ir,            // rom[rom_index]
    output wire [4:0]  rs1_number,
    input  wire [31:0] rs1,           // x[rs1_number]
    output wire [4:0]  rs2_number,
    input  wire [31:0] rs2,           // x[rs2_number]
    output wire        table_read,    // this cycle needs a word of table memory
    output wire [8:0]  table_index,
    input  wire [31:0] table_word,    // table[table_index]
    output wire        ram_read,      // this cycle needs a word of RAM
    output wire [10:0] ram_index,
    input  wire [31:0] ram_word,      // ram[ram_index]

    // store to RAM, in the second half of the cycle
    output wire [3:0]  ram_write,     // one bit per byte of ram[ram_index], bit 0 = bits 7:0
    output wire [31:0] ram_data,      // only the written bytes have a meaning

    // write to a register, at the rising edge that ends the cycle
    output wire        reg_write,
    output wire [4:0]  reg_number,    // the next two have a meaning only with reg_write
    output wire [31:0] reg_value,

    // state after the rising edge
    output reg  [31:0] next_pc,
    output reg  [31:0] next_now,
    output reg  [15:0] next_tone_p,
    output reg  [15:0] next_tone_c,
    output reg         next_spk,
    output reg  [5:0]  next_k1,
    output reg  [5:0]  next_k2,
    output reg         next_halted,
    output reg         next_fault,

    // steps on the way that [G] gives a name to
    output wire        tick,
    output wire        stall,
    output wire        bad,
    output wire        stop,
    output wire        go
);

    // ------------------------------------------------------------------ fetch
    // [G] ir = rom[pc[13:2]]
    assign rom_index = pc[13:2];

    // ----------------------------------------------------------------- decode
    // [R] Table "RV32I Base Instruction Set", one line here per line there, with
    // the same bits; "?" where the table has a register, an immediate or a fence field.
    localparam [5:0]
        NONE = 0,  LUI = 1,   AUIPC = 2, JAL = 3,   JALR = 4,
        BEQ = 5,   BNE = 6,   BLT = 7,   BGE = 8,   BLTU = 9,  BGEU = 10,
        LB = 11,   LH = 12,   LW = 13,   LBU = 14,  LHU = 15,
        SB = 16,   SH = 17,   SW = 18,
        ADDI = 19, SLTI = 20, SLTIU = 21, XORI = 22, ORI = 23, ANDI = 24,
        SLLI = 25, SRLI = 26, SRAI = 27,
        ADD = 28,  SUB = 29,  SLL = 30,  SLT = 31,  SLTU = 32,
        XOR = 33,  SRL = 34,  SRA = 35,  OR = 36,   AND = 37,
        FENCE = 38, ECALL = 39, EBREAK = 40, WFI = 41;

    // Which of the register fields an instruction uses: {rd, rs1, rs2}.
    // [R] "Base Instruction Formats". FENCE is in "SYS": [R] says its rd and rs1
    // fields shall be ignored.
    localparam [2:0] R = 3'b111, I = 3'b110, S = 3'b011, B = 3'b011,
                     U = 3'b100, J = 3'b100, SYS = 3'b000;

    reg [5:0] op;
    reg [2:0] uses;

    always @* begin
        casez (ir)
            //  funct7   rs2   rs1  f3    rd  opcode
            32'b???????_?????_?????_???_?????_0110111: {op, uses} = {LUI,    U};
            32'b???????_?????_?????_???_?????_0010111: {op, uses} = {AUIPC,  U};
            32'b???????_?????_?????_???_?????_1101111: {op, uses} = {JAL,    J};
            32'b???????_?????_?????_000_?????_1100111: {op, uses} = {JALR,   I};
            32'b???????_?????_?????_000_?????_1100011: {op, uses} = {BEQ,    B};
            32'b???????_?????_?????_001_?????_1100011: {op, uses} = {BNE,    B};
            32'b???????_?????_?????_100_?????_1100011: {op, uses} = {BLT,    B};
            32'b???????_?????_?????_101_?????_1100011: {op, uses} = {BGE,    B};
            32'b???????_?????_?????_110_?????_1100011: {op, uses} = {BLTU,   B};
            32'b???????_?????_?????_111_?????_1100011: {op, uses} = {BGEU,   B};
            32'b???????_?????_?????_000_?????_0000011: {op, uses} = {LB,     I};
            32'b???????_?????_?????_001_?????_0000011: {op, uses} = {LH,     I};
            32'b???????_?????_?????_010_?????_0000011: {op, uses} = {LW,     I};
            32'b???????_?????_?????_100_?????_0000011: {op, uses} = {LBU,    I};
            32'b???????_?????_?????_101_?????_0000011: {op, uses} = {LHU,    I};
            32'b???????_?????_?????_000_?????_0100011: {op, uses} = {SB,     S};
            32'b???????_?????_?????_001_?????_0100011: {op, uses} = {SH,     S};
            32'b???????_?????_?????_010_?????_0100011: {op, uses} = {SW,     S};
            32'b???????_?????_?????_000_?????_0010011: {op, uses} = {ADDI,   I};
            32'b???????_?????_?????_010_?????_0010011: {op, uses} = {SLTI,   I};
            32'b???????_?????_?????_011_?????_0010011: {op, uses} = {SLTIU,  I};
            32'b???????_?????_?????_100_?????_0010011: {op, uses} = {XORI,   I};
            32'b???????_?????_?????_110_?????_0010011: {op, uses} = {ORI,    I};
            32'b???????_?????_?????_111_?????_0010011: {op, uses} = {ANDI,   I};
            32'b0000000_?????_?????_001_?????_0010011: {op, uses} = {SLLI,   I};
            32'b0000000_?????_?????_101_?????_0010011: {op, uses} = {SRLI,   I};
            32'b0100000_?????_?????_101_?????_0010011: {op, uses} = {SRAI,   I};
            32'b0000000_?????_?????_000_?????_0110011: {op, uses} = {ADD,    R};
            32'b0100000_?????_?????_000_?????_0110011: {op, uses} = {SUB,    R};
            32'b0000000_?????_?????_001_?????_0110011: {op, uses} = {SLL,    R};
            32'b0000000_?????_?????_010_?????_0110011: {op, uses} = {SLT,    R};
            32'b0000000_?????_?????_011_?????_0110011: {op, uses} = {SLTU,   R};
            32'b0000000_?????_?????_100_?????_0110011: {op, uses} = {XOR,    R};
            32'b0000000_?????_?????_101_?????_0110011: {op, uses} = {SRL,    R};
            32'b0100000_?????_?????_101_?????_0110011: {op, uses} = {SRA,    R};
            32'b0000000_?????_?????_110_?????_0110011: {op, uses} = {OR,     R};
            32'b0000000_?????_?????_111_?????_0110011: {op, uses} = {AND,    R};
            32'b???????_?????_?????_000_?????_0001111: {op, uses} = {FENCE,  SYS};
            32'b0000000_00000_00000_000_00000_1110011: {op, uses} = {ECALL,  SYS};
            32'b0000000_00001_00000_000_00000_1110011: {op, uses} = {EBREAK, SYS};
            32'b0001000_00101_00000_000_00000_1110011: {op, uses} = {WFI,    SYS};  // [G]
            default:                                   {op, uses} = {NONE,   SYS};
        endcase
    end

    wire [4:0] rd = ir[11:7];
    assign rs1_number = ir[19:15];
    assign rs2_number = ir[24:20];

    // [G] a register number above 15 in a register field that is really used is illegal
    wire illegal = op == NONE
                || uses[2] && rd         > 15
                || uses[1] && rs1_number > 15
                || uses[0] && rs2_number > 15;

    // ------------------------------------------------------------- immediates
    // [R] figure "Types of immediate produced by RISC-V instructions"
    wire [31:0] i_imm = {{21{ir[31]}}, ir[30:25], ir[24:21], ir[20]};
    wire [31:0] s_imm = {{21{ir[31]}}, ir[30:25], ir[11:8], ir[7]};
    wire [31:0] b_imm = {{20{ir[31]}}, ir[7], ir[30:25], ir[11:8], 1'b0};
    wire [31:0] u_imm = {ir[31], ir[30:20], ir[19:12], 12'b0};
    wire [31:0] j_imm = {{12{ir[31]}}, ir[19:12], ir[20], ir[30:25], ir[24:21], 1'b0};

    // ----------------------------------------------------- jumps and branches
    wire is_jump = op == JAL || op == JALR;
    wire is_taken_branch = op == BEQ  && rs1 == rs2
                        || op == BNE  && rs1 != rs2
                        || op == BLT  && $signed(rs1) <  $signed(rs2)
                        || op == BGE  && $signed(rs1) >= $signed(rs2)
                        || op == BLTU && rs1 <  rs2
                        || op == BGEU && rs1 >= rs2;
    wire leaves = is_jump || is_taken_branch;
    // JALR: the lowest bit of the sum is set to zero
    wire [31:0] destination = op == JALR ? (rs1 + i_imm) & ~32'd1
                            : op == JAL  ? pc + j_imm
                            :              pc + b_imm;

    // ------------------------------------------------------- loads and stores
    wire is_load  = op == LB || op == LH || op == LW || op == LBU || op == LHU;
    wire is_store = op == SB || op == SH || op == SW;
    wire [2:0] size = op == LW || op == SW              ? 3'd4
                    : op == LH || op == LHU || op == SH ? 3'd2
                    :                                     3'd1;
    wire [31:0] address = rs1 + (is_store ? s_imm : i_imm);
    wire aligned = size == 4 ? address[1:0] == 0
                 : size == 2 ? address[0]   == 0
                 :             1'b1;

    // [G] memory map
    wire in_table = address >= 32'h10000 && address <= 32'h107FF;
    wire in_ram   = address >= 32'h20000 && address <= 32'h217FF;
    wire at_keys  = address == 32'h40000 && size == 4;
    wire at_time  = address == 32'h40004 && size == 4;
    wire at_tone  = address == 32'h40008 && size == 4;
    wire may_load  = aligned && (in_table || in_ram || at_keys || at_time || at_tone);
    wire may_store = aligned && (in_ram || at_tone);

    wire [31:0] table_offset = address - 32'h10000;
    wire [31:0] ram_offset   = address - 32'h20000;
    assign table_index = table_offset[10:2];
    assign ram_index   = ram_offset[12:2];

    // Byte order: [G] does not say. Little-endian, as in every RISC-V tool chain:
    // the byte at address a is bits 8*(a%4)+7 : 8*(a%4) of its word.
    wire [4:0]  bit_offset = 8 * address[1:0];
    wire [31:0] word = in_table ? table_word
                     : in_ram   ? ram_word
                     : at_keys  ? {26'd0, k2}
                     : at_time  ? now
                     :            {16'd0, tone_p};
    wire [31:0] part = word >> bit_offset;

    // --------------------------------------------- value for the register rd
    // Shift amounts are the lowest five bits of the immediate or of rs2.
    reg [31:0] value;
    always @* begin
        case (op)
            LUI:     value = u_imm;
            AUIPC:   value = pc + u_imm;
            JAL:     value = pc + 4;
            JALR:    value = pc + 4;
            LB:      value = {{24{part[7]}}, part[7:0]};
            LH:      value = {{16{part[15]}}, part[15:0]};
            LW:      value = part;
            LBU:     value = {24'd0, part[7:0]};
            LHU:     value = {16'd0, part[15:0]};
            ADDI:    value = rs1 + i_imm;
            SLTI:    value = $signed(rs1) < $signed(i_imm) ? 1 : 0;
            SLTIU:   value = rs1 < i_imm ? 1 : 0;
            XORI:    value = rs1 ^ i_imm;
            ORI:     value = rs1 | i_imm;
            ANDI:    value = rs1 & i_imm;
            SLLI:    value = rs1 << i_imm[4:0];
            SRLI:    value = rs1 >> i_imm[4:0];
            SRAI:    value = $signed(rs1) >>> i_imm[4:0];
            ADD:     value = rs1 + rs2;
            SUB:     value = rs1 - rs2;
            SLL:     value = rs1 << rs2[4:0];
            SLT:     value = $signed(rs1) < $signed(rs2) ? 1 : 0;
            SLTU:    value = rs1 < rs2 ? 1 : 0;
            XOR:     value = rs1 ^ rs2;
            SRL:     value = rs1 >> rs2[4:0];
            SRA:     value = $signed(rs1) >>> rs2[4:0];
            OR:      value = rs1 | rs2;
            AND:     value = rs1 & rs2;
            default: value = 0;                 // writes no register
        endcase
    end

    // --------------------------------------------- does the instruction happen
    assign tick  = now[13:0] == 14'h3FFF;
    assign stall = op == WFI && !tick;
    assign bad   = illegal
                || pc >= 32'h4000                       // fetch outside program memory
                || is_load  && !may_load
                || is_store && !may_store
                || leaves   && destination[1:0] != 0;
    assign stop  = bad || op == ECALL || op == EBREAK;
    assign go    = !reset && !halted && !stall && !stop;

    // ---------------------------------------------------------------- effects
    assign table_read = go && is_load && in_table;
    assign ram_read   = go && is_load && in_ram;

    wire [3:0] bytes = size == 4 ? 4'b1111 : size == 2 ? 4'b0011 : 4'b0001;
    assign ram_write = go && is_store && in_ram ? bytes << address[1:0] : 4'b0000;
    assign ram_data  = rs2 << bit_offset;

    assign reg_write  = go && uses[2] && rd != 0;
    assign reg_number = rd;
    assign reg_value  = value;

    // [G] "at the rising clock edge that ends the cycle"
    always @* begin
        if (reset) begin
            next_pc     = 0;
            next_now    = 0;
            next_tone_p = 0;
            next_tone_c = 0;
            next_spk    = 0;
            next_k1     = 0;
            next_k2     = 0;
            next_halted = 0;
            next_fault  = 0;
        end else begin
            next_now = now + 1;                 // always, also when halted
            next_k2  = k1;
            next_k1  = key;
            if (tone_c == 0) begin
                next_tone_c = tone_p;           // the old tone_p, also below
                next_spk    = !spk && tone_p != 0;
            end else begin
                next_tone_c = tone_c - 1;
                next_spk    = spk;
            end
            next_tone_p = go && is_store && at_tone ? rs2[15:0] : tone_p;
            next_pc     = !go ? pc : leaves ? destination : pc + 4;
            next_halted = halted || stop;
            next_fault  = fault || bad;
        end
    end
endmodule


// The whole machine: glass_spec with its registers and memories. One step per rising
// edge. Used to run programs on the specification (test_spec.py).
module glass_machine (
    input  wire        clk,
    input  wire        reset,
    input  wire [5:0]  key,
    output reg         spk,
    output reg         halted,
    output reg         fault
);
    reg [31:0] rom   [0:4095];
    reg [31:0] tables [0:511];
    reg [31:0] ram   [0:1535];
    reg [31:0] x     [0:15];                    // x[0] is never written; see x_of
    reg [31:0] pc, now;
    reg [15:0] tone_p, tone_c;
    reg [5:0]  k1, k2;

    wire [11:0] rom_index;
    wire [4:0]  rs1_number, rs2_number, reg_number;
    wire [8:0]  table_index;
    wire [10:0] ram_index;
    wire [3:0]  ram_write;
    wire [31:0] ram_data, reg_value, next_pc, next_now;
    wire [15:0] next_tone_p, next_tone_c;
    wire [5:0]  next_k1, next_k2;
    wire        reg_write, next_spk, next_halted, next_fault;
    wire        table_read, ram_read, tick, stall, bad, stop, go;

    // Registers above 15 do not exist. An instruction that uses one is illegal, so
    // the value given for them does not matter.
    wire [31:0] rs1 = rs1_number[3:0] == 0 ? 32'd0 : x[rs1_number[3:0]];
    wire [31:0] rs2 = rs2_number[3:0] == 0 ? 32'd0 : x[rs2_number[3:0]];

    glass_spec step (
        .reset(reset), .key(key), .pc(pc), .now(now), .tone_p(tone_p), .tone_c(tone_c),
        .spk(spk), .k1(k1), .k2(k2), .halted(halted), .fault(fault),
        .rom_index(rom_index), .ir(rom[rom_index]),
        .rs1_number(rs1_number), .rs1(rs1), .rs2_number(rs2_number), .rs2(rs2),
        .table_read(table_read), .table_index(table_index), .table_word(tables[table_index]),
        .ram_read(ram_read), .ram_index(ram_index), .ram_word(ram[ram_index]),
        .ram_write(ram_write), .ram_data(ram_data),
        .reg_write(reg_write), .reg_number(reg_number), .reg_value(reg_value),
        .next_pc(next_pc), .next_now(next_now), .next_tone_p(next_tone_p),
        .next_tone_c(next_tone_c), .next_spk(next_spk), .next_k1(next_k1), .next_k2(next_k2),
        .next_halted(next_halted), .next_fault(next_fault),
        .tick(tick), .stall(stall), .bad(bad), .stop(stop), .go(go)
    );

    integer b;
    always @(posedge clk) begin
        for (b = 0; b < 4; b = b + 1)
            if (ram_write[b]) ram[ram_index][8*b +: 8] <= ram_data[8*b +: 8];
        if (reg_write) x[reg_number[3:0]] <= reg_value;
        pc     <= next_pc;
        now    <= next_now;
        tone_p <= next_tone_p;
        tone_c <= next_tone_c;
        spk    <= next_spk;
        k1     <= next_k1;
        k2     <= next_k2;
        halted <= next_halted;
        fault  <= next_fault;
    end
endmodule

`default_nettype wire
