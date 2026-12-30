"""Platinum from first principles (Quantum ESPRESSO)

Part 2 used ready-made models of platinum. Quantum ESPRESSO starts from the
electrons instead. We squeeze and stretch the crystal and read off its
stiffness, then compare all three methods with the measured value.
CHANGE THIS AND RUN IT AGAIN:
"""
ENERGY_CUTOFF = 40        # detail of the calculation, in rydberg (30 is faster, 50 is finer)

import csv, hashlib, os, re, shutil, struct, urllib.request
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from tools import run, work, OUT, HERE, WHERE
BOOK_A, BOOK_B = 3.92, 280
UPF = "pt_pbe_v1.4.uspp.F.UPF"; URL = "https://www.physics.rutgers.edu/gbrv/" + UPF; SHA = "69f60fd2451b1845888681f987a801a2c45a8df104d0fe0b43ad4cd1c6e3ad81"

def pseudopotential(d):
    """The GBRV description of a platinum atom, downloaded once."""
    p = os.path.join(HERE, "data", UPF); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): urllib.request.urlretrieve(URL, p)
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != SHA: raise RuntimeError("The platinum data file is not the expected one: delete it from the data folder and run again.")
    shutil.copy(p, d)

def more_stack():
    """pw.exe needs more working memory (stack) than Windows gives it by default, so use a copy that asks for 512 MB."""
    src, dst = os.path.join(WHERE["msys"], "pw.exe"), os.path.join(WHERE["msys"], "pw_bigstack.exe")
    if not os.path.exists(dst):
        b = bytearray(open(src, "rb").read()); pe = struct.unpack_from("<I", b, 0x3C)[0]; struct.pack_into("<Q", b, pe + 24 + 72, 512*2**20); open(dst, "wb").write(b)
    return "pw_bigstack.exe"

d = work("quantum_espresso"); pseudopotential(d); exe = more_stack(); size = np.array([3.88, 3.93, 3.98, 4.03, 4.08]); en = []
for a in size:
    open(os.path.join(d, "pt.in"), "w").write(f"""&control
 calculation='scf', prefix='pt', outdir='./tmp', pseudo_dir='.'
/
&system
 ibrav=2, A={a}, nat=1, ntyp=1, ecutwfc={ENERGY_CUTOFF}, ecutrho={8*ENERGY_CUTOFF}, occupations='smearing', smearing='mv', degauss=0.02
/
&electrons
 conv_thr=1e-9
/
ATOMIC_SPECIES
Pt 195.08 {UPF}
ATOMIC_POSITIONS crystal
Pt 0 0 0
K_POINTS automatic
8 8 8 1 1 1
""")
    o = run("msys", exe, ["-in", "pt.in"], d, env={"OMP_NUM_THREADS": "1"}); en.append(float(re.findall(r"^!\s+total energy\s+=\s+(\S+)", o, re.M)[-1])*13.605693)
v = size**3/4; en = np.array(en); x = v**(-2/3); c = np.polyfit(x, en, 3)          # Birch-Murnaghan curve
xm = [r.real for r in np.roots(np.polyder(c)) if abs(r.imag) < 1e-9 and np.polyval(np.polyder(c, 2), r.real) > 0][0]; v0 = xm**-1.5; a0 = (4*v0)**(1/3)
B = v0*np.polyval(np.polyder(c, 2), xm)*(2/3*v0**(-5/3))**2*160.21766     # stiffness at the lowest point
print(f"Quantum ESPRESSO: atom spacing {a0:.3f} angstrom (measured {BOOK_A}), stiffness {B:.0f} GPa (measured about {BOOK_B})")
rows = [["Quantum_ESPRESSO", round(a0, 3), round(B)]]; f = os.path.join(OUT, "stent_metal.csv")
if os.path.exists(f): rows = [r for r in csv.reader(open(f))][1:] + rows
with open(os.path.join(OUT, "platinum_methods.csv"), "w", newline="") as h: csv.writer(h).writerows([["tool", "spacing_angstrom", "bulk_modulus_GPa"]] + rows)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.5, 3.8), constrained_layout=True, width_ratios=[1.3, 1]); s = np.linspace(size[0], size[-1], 100)
a1.plot(s, (np.polyval(c, (s**3/4)**(-2/3)) - np.polyval(c, xm))*1000, color="#7a5195"); a1.plot(size, (en - np.polyval(c, xm))*1000, "o", color="#7a5195"); a1.set(xlabel="Size of the crystal cube (angstrom)", ylabel="Extra energy per atom (meV)", title="Quantum ESPRESSO")
n = [r[0].replace("_", "\n") for r in rows]; b = a2.bar(n, [float(r[2]) for r in rows], color=["#1f6fb2", "#c2452d", "#7a5195"][-len(rows):], width=0.6); a2.bar_label(b); a2.axhline(BOOK_B, ls="--", color="#333", lw=1); a2.set(ylabel="Stiffness (GPa)", title="Dashed line: measured", ylim=(0, 340))
fig.savefig(os.path.join(OUT, "platinum_quantum.png"), dpi=150)
