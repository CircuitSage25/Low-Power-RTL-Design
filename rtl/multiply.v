`timescale 1ns/1ps
// Both variants register the product on enabled cycles and hold otherwise.
// The isolation switch is a synthesis-time parameter, not a runtime mux.
module multiply #(parameter ISOLATE = 0) (
    input wire clk, reset, enable,
    input wire [7:0] a, b,
    output reg [15:0] result
);
    wire [7:0] x = (ISOLATE && !enable) ? 8'b0 : a;
    wire [7:0] y = (ISOLATE && !enable) ? 8'b0 : b;
    wire [15:0] product = x * y;
    always @(posedge clk)
        if (reset) result <= 0;
        else if (enable) result <= product;
endmodule
