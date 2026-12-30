"""What is a stent metal like at the level of atoms? Platinum, used in some stents.

pymatgen describes the crystal, then ASE and LAMMPS each work out how hard it is
to squeeze (its bulk modulus), using two different models of the metal's atoms.
CHANGE THIS AND RUN IT AGAIN:
"""
SQUEEZE = 0.01          # stretch and squeeze the crystal by up to this fraction

import csv, os, re, subprocess, sys
sys.path = [p for p in sys.path if "lammps_app" not in p]     # use the LAMMPS module from venv, not the installer's own copy
import numpy as np
from pymatgen.core import Structure, Lattice
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
from ase.calculators.emt import EMT
from ase.eos import EquationOfState
from ase.units import GPa
from pymatgen.io.ase import AseAtomsAdaptor
import lammps, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); os.makedirs(OUT, exist_ok=True)
BOOK_A, BOOK_B = 3.92, 280      # measured spacing (angstrom) and bulk modulus (GPa), approximate

pt = Structure.from_spacegroup("Fm-3m", Lattice.cubic(BOOK_A), ["Pt"], [[0, 0, 0]])
print(f"pymatgen: {len(pt)} atoms per cube, symmetry {SpacegroupAnalyzer(pt).get_space_group_symbol()}, density {float(pt.density):.1f} g/cm3")
scale = np.linspace(1-SQUEEZE, 1+SQUEEZE, 11); vol = (BOOK_A*scale)**3/4

def ase_energy():
    e = []
    for s in scale:
        a = AseAtomsAdaptor.get_atoms(pt); a.set_cell(a.cell*s, scale_atoms=True); a.calc = EMT(); e.append(a.get_potential_energy()/4)
    return np.array(e)

def lammps_script(s, pot):
    return ["units metal", "atom_style atomic", "boundary p p p", f"lattice fcc {BOOK_A*s}", "region b block 0 4 0 4 0 4", "create_box 1 b",
            "create_atoms 1 box", "mass 1 195.08", "pair_style eam", f'pair_coeff 1 1 "{pot}"', "run 0"]

def lammps_energy():
    pot = os.path.join(os.path.dirname(lammps.__file__), "share", "lammps", "potentials", "Pt_u3.eam").replace("\\", "/")
    here = os.path.dirname(os.path.abspath(__file__))
    exe = os.environ.get("LMP_EXE") or os.path.join(here, "lammps_app", "bin", "lmp.exe"); e = []
    if os.path.exists(exe):         # use the stand-alone LAMMPS program: write an input file, run it, read the answer
        for s in scale:
            f = os.path.join(OUT, "platinum.in")
            with open(f, "w") as h: h.write("\n".join(lammps_script(s, pot) + ['variable pea equal pe/atoms', 'print "PER_ATOM $(v_pea:%.10f)"']) + "\n")
            r = subprocess.run([exe, "-in", f, "-log", "none"], capture_output=True, text=True, timeout=120)
            hit = re.findall(r"^PER_ATOM (\S+)", r.stdout, re.M)
            if not hit: raise RuntimeError("LAMMPS gave no answer: " + (r.stdout + r.stderr)[-600:])
            e.append(float(hit[-1]))
        print("LAMMPS: used the stand-alone program"); return np.array(e)
    for s in scale:                 # otherwise use LAMMPS from inside Python
        l = lammps.lammps(cmdargs=["-log", "none", "-screen", "none"])
        for c in lammps_script(s, pot): l.command(c)
        e.append(l.get_thermo("pe")/l.get_natoms()); l.close()
    return np.array(e)

fig, ax = plt.subplots(figsize=(7, 4.5)); rows = []
for name, en, c in (("ASE", ase_energy(), "#1f6fb2"), ("LAMMPS", lammps_energy(), "#c2452d")):
    v0, e0, B = EquationOfState(vol, en).fit(); a0, B = (4*v0)**(1/3), B/GPa; rows.append([name, round(a0, 3), round(B)])
    print(f"{name}: atom spacing {a0:.3f} angstrom (book {BOOK_A}), stiffness {B:.0f} GPa (book about {BOOK_B})")
    ax.plot(BOOK_A*scale, (en-e0)*1000, "o-", color=c, label=f"{name}: {B:.0f} GPa")
ax.set(xlabel="Size of the crystal cube (angstrom)", ylabel="Extra energy per atom (meV)", title="Squeezing or stretching platinum costs energy"); ax.legend(frameon=False, title="Stiffness")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "stent_metal.png"), dpi=150)
with open(os.path.join(OUT, "stent_metal.csv"), "w", newline="") as f: csv.writer(f).writerows([["tool", "spacing_angstrom", "bulk_modulus_GPa"]]+rows)
