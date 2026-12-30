// Counts heartbeats from ECG samples (12 bits, 250 per second) and works out beats per minute.
module beat_counter #(parameter THRESHOLD = 250, parameter QUIET = 62) (
    input  wire        clk, rst, sample_ready,
    input  wire [11:0] sample,
    output reg         beat,            // goes high for one clock at each heartbeat
    output reg  [7:0]  beats,           // beats counted so far
    output reg  [7:0]  bpm              // beats per minute, from the last gap between beats
);
    reg  [11:0] s1, s2, s3, s4;         // the last four samples
    reg  [9:0]  gap;                    // samples since the last beat
    reg  [2:0]  warm;                   // wait until the four samples are real
    reg  [13:0] left;                   // divider: 15000 / gap = beats per minute
    reg  [9:0]  by;
    reg  [7:0]  count;
    reg         dividing;
    wire [12:0] rise = {1'b0, sample} - {1'b0, s4};                 // how much the signal rose in 16 ms
    wire        steep = !rise[12] && rise[11:0] > THRESHOLD[11:0];  // a steep rise means a heartbeat spike

    always @(posedge clk) begin
        beat <= 1'b0;
        if (rst) begin
            {s1, s2, s3, s4} <= 48'd0; gap <= 10'd0; warm <= 3'd0; beats <= 8'd0; bpm <= 8'd0;
            left <= 14'd0; by <= 10'd1; count <= 8'd0; dividing <= 1'b0;
        end else begin
            if (sample_ready) begin
                s1 <= sample; s2 <= s1; s3 <= s2; s4 <= s3;
                if (gap != 10'd1023) gap <= gap + 10'd1;
                if (warm != 3'd7) warm <= warm + 3'd1;
                if (warm == 3'd7 && steep && (gap > QUIET[9:0] || beats == 8'd0)) begin
                    beat <= 1'b1; beats <= beats + 8'd1; gap <= 10'd1;
                    if (beats != 8'd0) begin left <= 14'd15000; by <= gap; count <= 8'd0; dividing <= 1'b1; end
                end
            end
            if (dividing) begin                                     // divide by repeated subtraction
                if (left >= {4'd0, by}) begin left <= left - {4'd0, by}; count <= count + 8'd1; end
                else begin bpm <= count; dividing <= 1'b0; end
            end
        end
    end
endmodule
