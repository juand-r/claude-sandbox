// Runs one program on the specification (glass_machine in spec.v) and prints its state.
// Started by test_spec.py, which writes the files.
//
//   +rom=F +tables=F +ram=F +regs=F   contents of the memories, for $readmemh, complete
//   +inputs=F       one byte per cycle: bit 6 reset, bits 5:0 key pads
//   +cycles=N       stop after N cycles
//   +untilhalt      or as soon as the machine has halted
//   +trace          print the state after every cycle, not only after the last
//   +dumpram        then print the RAM, one word per line

module spec_tb;
    localparam MOST_CYCLES = 1 << 17;
    reg clk = 0;
    reg [7:0] inputs [0:MOST_CYCLES-1];
    reg [7:0] in;
    wire spk, halted, fault;
    glass_machine m (.clk(clk), .reset(in[6]), .key(in[5:0]),
                     .spk(spk), .halted(halted), .fault(fault));

    reg [8*200:1] file;
    integer cycles, i, r;
    reg stop;

    task print_state;
        begin
            $write("%0d %h %h %h %h %b %h %h %b %b", i, m.pc, m.now, m.tone_p, m.tone_c,
                   spk, m.k1, m.k2, halted, fault);
            for (r = 1; r < 16; r = r + 1) $write(" %h", m.x[r]);
            $write("\n");
        end
    endtask

    task missing(input [8*8:1] name);
        begin
            $display("spec_tb: +%0s is missing or wrong", name);
            $finish(0);
        end
    endtask

    initial begin
        if (!$value$plusargs("cycles=%d", cycles) || cycles > MOST_CYCLES) missing("cycles");
        if ($value$plusargs("rom=%s", file))    $readmemh(file, m.rom);    else missing("rom");
        if ($value$plusargs("tables=%s", file)) $readmemh(file, m.tables); else missing("tables");
        if ($value$plusargs("ram=%s", file))    $readmemh(file, m.ram);    else missing("ram");
        if ($value$plusargs("regs=%s", file))   $readmemh(file, m.x);      else missing("regs");
        if ($value$plusargs("inputs=%s", file)) $readmemh(file, inputs, 0, cycles - 1);
        else missing("inputs");
        stop = 0;
        for (i = 0; i < cycles && !stop; i = i + 1) begin
            in = inputs[i];
            #1 clk = 1;
            #1 clk = 0;
            if ($test$plusargs("trace")) print_state;
            stop = $test$plusargs("untilhalt") && halted && !in[6];
        end
        if (!$test$plusargs("trace")) print_state;
        if ($test$plusargs("dumpram"))
            for (r = 0; r < 1536; r = r + 1) $display("%h", m.ram[r]);
        $finish(0);
    end
endmodule
