"""Runs every part and writes results/report.html"""
import base64, csv, html, os, subprocess, sys, platform
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "results"); os.makedirs(R, exist_ok=True); logs = {}
PARTS = [("part1_plaque.py", ["cap_stress.csv", "cap_stress.png", "plaque_maps.png"]), ("part2_stent_metal.py", ["stent_metal.csv", "stent_metal.png"]), ("part3_patch_battery.py", ["patch_battery.csv", "patch_battery.png"]),
         ("part4_blood_flow.py", ["blood_flow.csv", "blood_flow.png", "artery_3d.png"]), ("part5_three_solvers.py", ["three_solvers.csv", "three_solvers.png"]), ("part6_platinum_quantum.py", ["platinum_methods.csv", "platinum_quantum.png"]),
         ("part7_ecg_circuit.py", ["ecg_circuit.csv", "ecg_circuit.png", "ecg_samples.csv"]), ("part8_heartbeat_chip.py", ["heartbeat_chip.csv", "heartbeat_chip.png"]), ("part9_circuit_board.py", ["circuit_board.csv", "circuit_board.svg", "circuit_board.kicad_pcb"])]
ONLY = [a for a in sys.argv[1:] if a.isdigit()]          # "run_all.py 4 7" runs only parts 4 and 7 and keeps the other results
for p, made in PARTS:
    saved = os.path.join(R, p + ".log")
    if ONLY and p[4] not in ONLY: logs[p] = open(saved, encoding="utf-8").read() if os.path.exists(saved) else "THIS PART FAILED\nNot run yet"; continue
    for f in made:
        if os.path.exists(os.path.join(R, f)): os.remove(os.path.join(R, f))   # never show old results as new
    r = subprocess.run([sys.executable, os.path.join(H, p)], capture_output=True, text=True, errors="replace", cwd=H)
    logs[p] = r.stdout if r.returncode == 0 else "THIS PART FAILED\n" + (r.stdout + r.stderr)[-1500:]; open(saved, "w", encoding="utf-8").write(logs[p]); print("==", p, "OK" if r.returncode == 0 else "FAILED"); print(logs[p], flush=True)
def img(n):
    p = os.path.join(R, n); kind = "svg+xml" if n.endswith("svg") else "png"; return f'<img alt="{n}" src="data:image/{kind};base64,{base64.b64encode(open(p,"rb").read()).decode()}">' if os.path.exists(p) else "<p><b>No picture: this part failed.</b></p>"
def table(n):
    p = os.path.join(R, n)
    if not os.path.exists(p): return ""
    rows = list(csv.reader(open(p))); return "<div class=t><table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{html.escape(c.replace('_', ' '))}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table></div>"
def log(p): return f"<details><summary>What the program printed</summary><pre>{html.escape(logs[p])}</pre></details>"
page = f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>From plaque to patch</title>
<style>body{{font:17px/1.6 Georgia,serif;max-width:760px;margin:40px auto;padding:0 20px;color:#222}}h1{{font-size:32px;line-height:1.2}}h2{{margin-top:44px}}img{{width:100%}}table{{border-collapse:collapse;font:14px sans-serif}}td,th{{border-bottom:1px solid #ccc;padding:6px 10px;text-align:right}}.t{{overflow-x:auto}}pre{{white-space:pre-wrap;font-size:13px}}</style>
<h1>From plaque to patch</h1><p>A learning project that follows one story: a plaque narrows an artery, a stent holds it open, and a patch on the skin listens to the heart. Nineteen engineering programs each do one step, and wherever possible one checks another.</p>
<h2>1. The plaque</h2><p>As the cap over the fatty core gets thinner, the stress in it rises, and higher blood pressure raises it further. Pathologists often call a cap under 65 micrometres "thin".</p>{img("cap_stress.png")}{img("plaque_maps.png")}{table("cap_stress.csv")}<p>Tools: CadQuery (drawing), Gmsh (triangles), scikit-fem (stress).</p>{log("part1_plaque.py")}
<h2>2. The stent metal</h2><p>Some stents contain platinum. Two atom-level models give nearly the same stiffness, close to the measured value of about 280 GPa. Real stents are alloys, not pure platinum.</p>{img("stent_metal.png")}{table("stent_metal.csv")}<p>Tools: pymatgen (crystal), ASE and LAMMPS (stiffness).</p>{log("part2_stent_metal.py")}
<h2>3. The patch battery</h2><p>Halving the current roughly doubles the running time.</p>{img("patch_battery.png")}{table("patch_battery.csv")}<p>Tool: PyBaMM.</p>{log("part3_patch_battery.py")}
<h2>4. The blood flow</h2><p>Blood speeds up through the narrowing and loses pressure. OpenFOAM and SU2 solve the same flow separately and should agree. In the healthy stretch both should match Poiseuille's law.</p>{img("artery_3d.png")}{img("blood_flow.png")}{table("blood_flow.csv")}<p>Tools: OpenSCAD (3D drawing), OpenFOAM and SU2 (flow).</p>{log("part4_blood_flow.py")}
<h2>5. Checking the stress</h2><p>Three stress programs solve the same healthy artery wall, where the right answer is known from Lame's formula.</p>{img("three_solvers.png")}{table("three_solvers.csv")}<p>Tools: CalculiX, Elmer, FEniCSx.</p>{log("part5_three_solvers.py")}
<h2>6. Platinum from its electrons</h2><p>Quantum ESPRESSO starts from the electrons instead of a ready-made model. With the standard method used here (PBE), it usually makes platinum slightly too big and too soft, and it does so here.</p>{img("platinum_quantum.png")}{table("platinum_methods.csv")}<p>Tool: Quantum ESPRESSO, with the GBRV data file for platinum.</p>{log("part6_platinum_quantum.py")}
<h2>7. The patch's circuit</h2><p>The ECG at the skin is tiny and noisy. This circuit amplifies it and turns down the drift and the hum. The ECG is made up.</p>{img("ecg_circuit.png")}{table("ecg_circuit.csv")}<p>Tools: ngspice and Xyce.</p>{log("part7_ecg_circuit.py")}
<h2>8. The patch's chip</h2><p>A small digital chip listens to the filtered ECG from part 7, marks each heartbeat and works out the rate.</p>{img("heartbeat_chip.png")}{table("heartbeat_chip.csv")}<p>Tools: Verilator (simulation), Yosys (logic gates).</p>{log("part8_heartbeat_chip.py")}
<h2>9. The patch's circuit board</h2><p>The circuit from part 7 laid out on a board. Red tracks are on the front, blue on the back. KiCad checks the spacing and the connections. It has not been built or tested.</p>{img("circuit_board.svg")}{table("circuit_board.csv")}<p>Tool: KiCad.</p>{log("part9_circuit_board.py")}
<h2>Limits</h2><p>The sizes, tissue stiffness and patch currents are assumed. Real artery tissue is not this simple, and most parts share a story, not data (the chip does listen to the circuit's output). It is for learning, not patient care.</p><p>Run on {html.escape(platform.system()+" "+platform.release())}, Python {platform.python_version()}.</p>"""
open(os.path.join(R, "report.html"), "w", encoding="utf-8").write(page); print("Report: results/report.html"); sys.exit(any(l.startswith("THIS PART FAILED") for l in logs.values()))
