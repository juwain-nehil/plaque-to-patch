"""Can the patch hear the heart through the noise? (ngspice, Xyce)

A patch picks up a tiny ECG, buried in slow drift (breathing) and mains hum.
This circuit amplifies the ECG and turns the rest down. ngspice and Xyce both simulate
it, and we check them against the filter formula. The ECG here is made up.
CHANGE THESE AND RUN IT AGAIN:
"""
HEART_RATE = 72           # beats per minute in the made-up ECG
MAINS_HUM  = 0.3          # size of the 50 Hz hum compared with the ECG spike

import csv, os
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from tools import run, work, OUT
R1, C1, R2, R3, R4, C2 = 330e3, 1e-6, 1e3, 499e3, 39e3, 100e-9      # the same parts are on the board in part 9
F1, F2, GAIN = 1/(2*np.pi*R1*C1), 1/(2*np.pi*R4*C2), 1 + R3/R2
formula = lambda f: abs(GAIN*(1j*f/F1)/(1 + 1j*f/F1)/(1 + 1j*f/F2)**2)
T, FS = 12.0, 500; t = np.arange(0, T, 1/FS); beat = 60/HEART_RATE; ph = (t - 0.4) % beat; ph = np.where(ph > beat - 0.4, ph - beat, ph); k = min(1, beat**0.5)
ecg = sum(a*np.exp(-((ph - c*k)/w)**2/2) for a, c, w in ((0.12, -0.18, 0.022), (-0.12, -0.026, 0.009), (1.0, 0, 0.010), (-0.22, 0.028, 0.009), (0.28, 0.27, 0.042)))
skin = 1e-3*(ecg + 0.5*np.sin(2*np.pi*0.25*t) + MAINS_HUM*np.sin(2*np.pi*50*t))      # volts
pwl = "\n".join("+ " + " ".join(f"{a:.4f} {b:.6e}" for a, b in zip(t[i:i+4], skin[i:i+4])) for i in range(0, len(t), 4))
def netlist(src, tail): return f"""* ECG front end: high-pass, amplifier, two low-pass stages
{src}
C1 skin hp {C1}
R1 hp 0 {R1}
* amplifier 1 (ideal op-amp, 1e6 open-loop gain) with gain 1+R3/R2
E1 amp 0 hp fb 1e6
R3 amp fb {R3}
R2 fb 0 {R2}
R4 amp lp1 {R4}
C2 lp1 0 {C2}
* amplifier 2 (ideal buffer)
E2 buf 0 lp1 buf 1e6
R5 buf out {R4}
C3 out 0 {C2}
{tail}
.end
"""
def ngspice():
    d = work("ngspice"); w = lambda n, s: open(os.path.join(d, n), "w").write(s)
    w("ac.cir", netlist("V1 skin 0 DC 0 AC 1", ".control\nset wr_singlescale\nac dec 20 0.05 500\nwrdata ac.txt vm(out)\nquit\n.endc"))
    w("ecg.cir", netlist("V1 skin 0 PWL(\n" + pwl + ")", f".control\nset wr_singlescale\ntran 1m {T-0.01} 0 1m\nwrdata ecg.txt v(out)\nquit\n.endc"))
    for f in ("ac.cir", "ecg.cir"): run("msys", "ngspice_con.exe", ["-b", f], d, ok=(0, 1))
    return np.loadtxt(os.path.join(d, "ac.txt")), np.loadtxt(os.path.join(d, "ecg.txt"))
def xyce():
    d = work("xyce"); w = lambda n, s: open(os.path.join(d, n), "w").write(s)
    w("ac.cir", netlist("V1 skin 0 DC 0 AC 1", ".ac dec 20 0.05 500\n.print ac format=csv file=ac.csv VM(out)")); w("ecg.cir", netlist("V1 skin 0 PWL(\n" + pwl + ")", f".tran 1m {T-0.01} 0 1m\n.print tran format=csv file=ecg.csv V(out)"))
    for f in ("ac.cir", "ecg.cir"): run("xyce", "Xyce.exe", [f], d)
    return tuple(np.genfromtxt(os.path.join(d, f), delimiter=",", skip_header=1)[:, :2] for f in ("ac.csv", "ecg.csv"))
(na, nt), (xa, xt) = ngspice(), xyce(); rows = []
for name, a in (("ngspice", na), ("Xyce", xa)):
    e = 100*abs(a[:, 1]/formula(a[:, 0]) - 1).max(); g = lambda f: float(np.interp(f, a[:, 0], a[:, 1])); rows.append([name, round(g(10)), round(100*g(0.25)/g(10)), round(100*g(50)/g(10)), round(e, 3)])
    print(f"{name}: amplifies the ECG {g(10):.0f} times, keeps {100*g(0.25)/g(10):.0f}% of the slow drift and {100*g(50)/g(10):.0f}% of the hum; at most {e:.3f}% from the formula")
u = np.arange(1, T - 0.05, 0.004); gap = abs(np.interp(u, nt[:, 0], nt[:, 1]) - np.interp(u, xt[:, 0], xt[:, 1])).max()*1000; print(f"The two programs' ECG traces differ by at most {gap:.2f} millivolts (the spikes are about {np.interp(u, nt[:, 0], nt[:, 1]).max()*1000:.0f})")
with open(os.path.join(OUT, "ecg_circuit.csv"), "w", newline="") as f: csv.writer(f).writerows([["tool", "gain", "slow_drift_kept_%", "mains_hum_kept_%", "largest_difference_from_formula_%"]] + rows)
s = np.arange(0, T - 0.02, 0.004); np.savetxt(os.path.join(OUT, "ecg_samples.csv"), np.c_[s, np.interp(s, nt[:, 0], nt[:, 1])], delimiter=",", header=f"time_s,volts,heart_rate={HEART_RATE}", fmt="%.6f")   # what the chip in part 8 listens to
fig, ax = plt.subplots(3, 1, figsize=(7, 7.6), constrained_layout=True)
m = (t > 5) & (t < 10); ax[0].plot(t[m], skin[m]*1e3, color="#888", lw=0.8); ax[0].set(ylabel="Skin signal (mV)", title="Before: drift and hum")
m = lambda q: (q[:, 0] > 5) & (q[:, 0] < 10); ax[1].plot(nt[m(nt)][:, 0], nt[m(nt)][:, 1], color="#1f6fb2", lw=2, label="ngspice"); ax[1].plot(xt[m(xt)][:, 0], xt[m(xt)][:, 1], "--", color="#c2452d", lw=1, label="Xyce"); ax[1].set(ylabel="After filter (V)", xlabel="Time (s)", title="After: the heartbeat stands out"); ax[1].legend(frameon=False, ncols=2, loc="upper right"); ax[1].margins(y=0.25)
f = np.logspace(np.log10(0.05), np.log10(500), 300); ax[2].loglog(f, formula(f), color="#222", lw=1, label="Formula"); ax[2].loglog(na[::4, 0], na[::4, 1], "o", mfc="none", color="#1f6fb2", label="ngspice"); ax[2].loglog(xa[2::4, 0], xa[2::4, 1], "^", mfc="none", color="#c2452d", label="Xyce")
ax[2].set(xlabel="Frequency (Hz)", ylabel="Amplification", title="What the circuit lets through"); ax[2].legend(frameon=False); fig.savefig(os.path.join(OUT, "ecg_circuit.png"), dpi=150)
