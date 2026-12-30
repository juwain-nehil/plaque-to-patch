"""A tiny chip that counts heartbeats (Verilator, Yosys)

beat_counter.v describes the chip. Verilator turns it into a fast simulation
and feeds it the filtered ECG from part 7. Yosys works out how many logic
gates it needs. If you change HEART_RATE in part 7, the chip should follow.
CHANGE THIS AND RUN IT AGAIN:
"""
THRESHOLD = 250           # how steep a rise counts as a heartbeat (12-bit steps in 16 ms)

import csv, glob, json, os, shutil
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from tools import run, work, OUT, HERE, WHERE
src = os.path.join(OUT, "ecg_samples.csv")
if not os.path.exists(src): raise SystemExit("Run part 7 first: the chip listens to its ECG.")
true = float(open(src).readline().split("heart_rate=")[1]); t, volts = np.loadtxt(src, delimiter=",", skiprows=1).T; adc = np.clip(np.round((volts + 1.65)/3.3*4095), 0, 4095).astype(int)
MAIN = """#include "Vbeat_counter.h"
#include "verilated.h"
#include <cstdio>
double sc_time_stamp() { return 0; }
int main() {
    Vbeat_counter c; int s, n = 0; FILE* in = fopen("samples.txt", "r"); FILE* out = fopen("beats.txt", "w");
    auto tick = [&]() { c.clk = 0; c.eval(); c.clk = 1; c.eval(); };
    c.rst = 1; c.sample_ready = 0; c.sample = 0; tick(); tick(); c.rst = 0;
    while (fscanf(in, "%d", &s) == 1) {
        c.sample = s; c.sample_ready = 1; tick(); int b = c.beat; c.sample_ready = 0;
        for (int i = 0; i < 260; i++) tick();                       // time for the divider to finish
        if (b) fprintf(out, "%d %d %d\\n", n, c.beats, c.bpm);
        n++;
    }
    c.final(); fclose(in); fclose(out); return 0;
}
"""
def verilator():
    d = work("verilator"); shutil.copy(os.path.join(HERE, "beat_counter.v"), d); open(os.path.join(d, "main.cpp"), "w").write(MAIN); open(os.path.join(d, "samples.txt"), "w").write("\n".join(map(str, adc)))
    root = os.path.join(os.path.dirname(WHERE["msys"]), "share", "verilator").replace("\\", "/"); env = {"VERILATOR_ROOT": root}
    run("msys", "verilator_bin.exe", ["--cc", "-Wall", f"-GTHRESHOLD={THRESHOLD}", "--Mdir", "obj", "beat_counter.v"], d, env=env); inc = root + "/include"
    if os.environ.get("PLAQUE_WRAPPER"): inc = "Z:" + os.path.realpath(root) + "/include"
    cpp = ["obj/" + os.path.basename(f) for f in glob.glob(os.path.join(d, "obj", "*.cpp"))] + [inc + "/verilated.cpp", inc + "/verilated_threads.cpp"]
    run("msys", "g++.exe", ["-O1", "-std=c++17", "-Iobj", "-I" + inc, "-I" + inc + "/vltstd", "-o", "chip.exe", "main.cpp"] + cpp, d)
    b = WHERE["here"] = d; run("here", "chip.exe", cwd=d, extra=[WHERE["msys"]]); return np.loadtxt(os.path.join(b, "beats.txt"), ndmin=2)
def yosys():
    d = work("yosys"); shutil.copy(os.path.join(HERE, "beat_counter.v"), d)
    run("msys", "yosys.exe", ["-q", "-p", f"read_verilog beat_counter.v; chparam -set THRESHOLD {THRESHOLD} beat_counter; synth -top beat_counter -flatten; abc -g AND,OR,XOR,NAND,NOR; tee -o stat.json stat -json"], d)
    s = open(os.path.join(d, "stat.json")).read(); c = json.loads(s[s.index("{"):])["modules"]; c = c[next(k for k in c if "beat_counter" in k)]["num_cells_by_type"]; mem = sum(v for k, v in c.items() if "DFF" in k); return sum(c.values()) - mem, mem
b = verilator(); gates, bits = yosys(); found = b[2:, 2].mean() if len(b) > 2 else 0
print(f"Verilator: the chip counted {len(b)} heartbeats in {t[-1]:.0f} seconds and read {found:.0f} beats per minute (the ECG was made at {true:.0f})"); print(f"Yosys: the chip needs {gates} logic gates and {bits} bits of memory")
if abs(found - true) > 3: print("The chip got it wrong: try another THRESHOLD.")
with open(os.path.join(OUT, "heartbeat_chip.csv"), "w", newline="") as f: csv.writer(f).writerows([["heart_rate_in_ECG", "chip_reads", "beats_counted", "logic_gates", "memory_bits"], [round(true), round(found), len(b), gates, bits]])
fig, ax = plt.subplots(figsize=(7, 3.6), constrained_layout=True); ax.plot(t, adc, color="#1f6fb2", lw=1); i = b[:, 0].astype(int); ax.plot(t[i], adc[i], "v", color="#c2452d", ms=8, label="Chip says: heartbeat"); ax.set(xlabel="Time (s)", ylabel="ECG sample (0 to 4095)", title=f"The chip reads {found:.0f} beats per minute"); ax.legend(frameon=False, loc="upper right"); ax.margins(y=0.2); fig.savefig(os.path.join(OUT, "heartbeat_chip.png"), dpi=150)
