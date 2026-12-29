`timescale 1ns/1ps
module top;
    bit clk, reset, enable, fault;
    bit [7:0] a,b;
    wire [15:0] baseline, isolated;
    multiply #(.ISOLATE(0)) ref_dut(clk,reset,enable,a,b,baseline);
    multiply #(.ISOLATE(1)) iso_dut(clk,reset,enable,a,b,isolated);
    wire [15:0] raw_product = ref_dut.product;
    wire [15:0] gated_product = iso_dut.product;
    always #5 clk = !clk;
    bit [15:0] expected;
    int checks, raw_bits, gated_bits;
    bit [15:0] last_raw,last_gated;
    function automatic int flips(input bit [15:0] v);
        int n;
        n = 0;
        for (int k=0;k<16;k++) if (v[k]) n++;
        flips = n;
    endfunction
    task automatic apply(input bit en, rst, input bit [7:0] aa,bb);
        bit [15:0] partial;
        @(negedge clk);
        a=aa; b=bb; enable=en; reset=rst;
        // Independent shift-and-add reference, including reset priority.
        partial = 0;
        for (int k=0;k<8;k++) if (bb[k]) partial = partial + ({8'b0,aa} << k);
        if (rst) expected = 0;
        else if (en) expected = partial;
        @(posedge clk);
        #1;
        if (baseline !== expected || (isolated ^ {15'b0,fault && !en && !rst}) !== expected)
            $fatal(1,"product mismatch at %0t expected=%h reference=%h isolated=%h",$time,expected,baseline,isolated);
        if (raw_product !== partial || gated_product !== (en ? partial : 0))
            $fatal(1,"incorrect operand isolation");
        checks++;
    endtask

    // Each scenario replays an identical deterministic input stream.
    task automatic measure(input int active, input bit alternate);
        int enabled_cycles;
        bit [31:0] state;
        enabled_cycles = 0;
        state = 32'h13579bdf;
        apply(0,1,0,0);
        last_raw=0; last_gated=0; raw_bits=0; gated_bits=0;
        for (int i=0;i<4096;i++) begin
            state = state ^ (state << 13);
            state = state ^ (state >> 17);
            state = state ^ (state << 5);
            apply(alternate ? !i[0] : ((i%16)<active),0,state[7:0],state[15:8]);
            if (enable) enabled_cycles++;
            raw_bits += flips(last_raw ^ raw_product);
            gated_bits += flips(last_gated ^ gated_product);
            last_raw = raw_product; last_gated = gated_product;
        end
        if (enabled_cycles != 256*active) $fatal(1,"enable count mismatch");
        if ((active==16 && raw_bits!=gated_bits) || (active==0 && gated_bits!=0))
            $fatal(1,"unexpected switching counts for active=%0d",active);
        if (alternate)
            $display("ACTIVITY alternating 8/16 | baseline=%0d isolated=%0d",raw_bits,gated_bits);
        else
            $display("ACTIVITY %0d/16 enabled | baseline=%0d isolated=%0d",active,raw_bits,gated_bits);
    endtask
    initial begin
        fault=$test$plusargs("FAULT");
        if (!fault) begin $dumpfile("build/trace.vcd"); $dumpvars(0,top); end
        apply(1,1,255,255);
        apply(1,0,12,9);
        apply(0,0,255,255);
        apply(0,0,17,23);
        apply(0,0,97,31);
        apply(1,0,7,11);
        for (int i=0;i<65536;i++) apply(1,0,i[15:8],i[7:0]);
        measure(0,0); measure(4,0); measure(8,0); measure(12,0); measure(16,0);
        measure(8,1);
        $display("PASS multiply | 65536 byte pairs | %0d checked cycles | 6 activity profiles",checks);
        $finish;
    end
endmodule
