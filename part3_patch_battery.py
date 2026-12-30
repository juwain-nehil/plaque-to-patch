"""How long could a small battery run a monitoring patch? (PyBaMM)
CHANGE THIS AND RUN IT AGAIN:
"""
CURRENTS_MA = [5, 10, 40]     # average current the patch uses, milliamps (assumed)

import csv, os, numpy as np, pybamm
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); os.makedirs(OUT, exist_ok=True)
pybamm.set_logging_level("ERROR"); fig, ax = plt.subplots(figsize=(7, 4.5)); rows = []
for ma, c in zip(CURRENTS_MA, ("#1f6fb2", "#3a8f5c", "#c2452d", "#7a5195")):
    model = pybamm.lithium_ion.SPM(); par = model.default_parameter_values; cap = par["Nominal cell capacity [A.h]"]
    T = 1.5*cap/(ma/1000)*3600; par["Current function [A]"] = ma/1000; sol = pybamm.Simulation(model, parameter_values=par).solve([0, T], t_interp=np.linspace(0, T, 400))
    t, v = sol["Time [h]"].entries, sol["Voltage [V]"].entries; rows.append([ma, round(t[-1], 1)])
    print(f"{ma} mA: runs {t[-1]:.0f} hours ({t[-1]/24:.1f} days) on a {cap*1000:.0f} mAh cell"); ax.plot(t/24, v, color=c, label=f"{ma} mA")
ax.set(xlabel="Time (days)", ylabel="Battery voltage (V)", title="A patch that uses less current runs for longer"); ax.legend(frameon=False, title="Current used")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "patch_battery.png"), dpi=150)
with open(os.path.join(OUT, "patch_battery.csv"), "w", newline="") as f: csv.writer(f).writerows([["current_mA", "hours"]]+rows)
