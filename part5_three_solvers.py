"""Can we trust the stress numbers? (CalculiX, Elmer, FEniCSx)

Three different programs work out the stretching stress in the same healthy
artery wall (same sizes and stiffness as part 1). The right answer is known
from Lame's formula, so we can see how close each one gets.
CHANGE THESE AND RUN IT AGAIN:
"""
PRESSURE_MMHG = 120
WALL_MM       = 1.0          # wall thickness

import csv, os
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from tools import run, work, OUT, WHERE
A, B, E, NU = 2.0, 2.0 + WALL_MM, 600.0, 0.45     # inner and outer radius (mm), stiffness (kPa), Poisson's ratio
P = PRESSURE_MMHG*0.133322                        # kPa
lame = lambda r: P*A*A/(B*B - A*A)*(1 + B*B/r**2)
NR, NT = 10, 20                                   # grid: across the wall, around a quarter circle
r = np.linspace(A, B, 2*NR+1); th = np.linspace(0, np.pi/2, 2*NT+1); at = lambda i, j: (r[i]*np.cos(th[j]), r[i]*np.sin(th[j]))   # curved elements: corners plus mid-points
KEY = [(i, j) for i in range(2*NR+1) for j in range(2*NT+1) if not (i % 2 and j % 2)]; ID = {k: n for n, k in enumerate(KEY)}; nid = lambda i, j: ID[(i, j)]
XY = np.array([at(i, j) for i, j in KEY]); XY[abs(XY) < 1e-12] = 0
QUAD = [[nid(2*i+a, 2*j+b) for a, b in ((0, 0), (2, 0), (2, 2), (0, 2), (1, 0), (2, 1), (1, 2), (0, 1))] for i in range(NR) for j in range(NT)]

def calculix():
    d = work("calculix"); s = ["*NODE, NSET=ALL"] + [f"{k+1}, {x:.10f}, {y:.10f}, 0." for k, (x, y) in enumerate(XY)] + ["*ELEMENT, TYPE=CPE8R, ELSET=WALL"] + [f"{k+1}, " + ", ".join(str(n+1) for n in q) for k, q in enumerate(QUAD)]
    s += ["*NSET, NSET=XAXIS"] + [f"{nid(i, 0)+1}," for i in range(2*NR+1)] + ["*NSET, NSET=YAXIS"] + [f"{nid(i, 2*NT)+1}," for i in range(2*NR+1)] + ["*MATERIAL, NAME=ARTERY", "*ELASTIC", f"{E}, {NU}", "*SOLID SECTION, ELSET=WALL, MATERIAL=ARTERY", "1.",
          "*BOUNDARY", "XAXIS, 2, 2, 0.", "YAXIS, 1, 1, 0.", "*STEP", "*STATIC, SOLVER=SPOOLES", "*DLOAD"] + [f"{j+1}, P4, {P}" for j in range(NT)] + ["*EL PRINT, ELSET=WALL", "S, COORD", "*END STEP"]
    open(os.path.join(d, "artery.inp"), "w").write("\n".join(s) + "\n"); run("msys", "ccx.exe", ["-i", "artery"], d)
    blocks = open(os.path.join(d, "artery.dat")).read().split("\n\n"); num = lambda b: np.array([[float(v) for v in l.split()] for l in b.strip().split("\n") if len(l.split()) >= 5])
    sxx = next(num(blocks[k+1]) for k, b in enumerate(blocks) if "stresses" in b); co = next(num(blocks[k+1]) for k, b in enumerate(blocks) if "coordinates" in b)
    x, y = co[:, 2], co[:, 3]; rr = np.hypot(x, y); c, sn = x/rr, y/rr
    return rr, sxx[:, 2]*sn**2 + sxx[:, 3]*c**2 - 2*sxx[:, 5]*sn*c

def elmer():
    d = work("elmer"); os.makedirs(os.path.join(d, "mesh")); m = os.path.join(d, "mesh")
    edge = [(1, 1 + j, nid(0, 2*j+2), nid(0, 2*j), nid(0, 2*j+1)) for j in range(NT)] + [(2, 1 + (NR-1)*NT + j, nid(2*NR, 2*j), nid(2*NR, 2*j+2), nid(2*NR, 2*j+1)) for j in range(NT)]
    edge += [(3, 1 + i*NT, nid(2*i, 0), nid(2*i+2, 0), nid(2*i+1, 0)) for i in range(NR)] + [(4, 1 + i*NT + NT-1, nid(2*i+2, 2*NT), nid(2*i, 2*NT), nid(2*i+1, 2*NT)) for i in range(NR)]
    open(os.path.join(m, "mesh.header"), "w").write(f"{len(XY)} {len(QUAD)} {len(edge)}\n2\n203 {len(edge)}\n408 {len(QUAD)}\n")
    open(os.path.join(m, "mesh.nodes"), "w").write("".join(f"{k+1} -1 {x:.12e} {y:.12e} 0.0\n" for k, (x, y) in enumerate(XY)))
    open(os.path.join(m, "mesh.elements"), "w").write("".join(f"{k+1} 1 408 " + " ".join(str(n+1) for n in q) + "\n" for k, q in enumerate(QUAD)))
    open(os.path.join(m, "mesh.boundary"), "w").write("".join(f"{k+1} {t} {p} 0 203 {a+1} {b+1} {c+1}\n" for k, (t, p, a, b, c) in enumerate(edge)))
    open(os.path.join(d, "artery.sif"), "w").write(f"""Header
  Mesh DB "." "mesh"
End
Simulation
  Coordinate System = Cartesian 2D
  Simulation Type = Steady state
  Steady State Max Iterations = 1
End
Body 1
  Equation = 1
  Material = 1
End
Equation 1
  Active Solvers(2) = 1 2
End
Material 1
  Youngs Modulus = {E}
  Poisson Ratio = {NU}
End
Solver 1
  Equation = "Elasticity"
  Procedure = "StressSolve" "StressSolver"
  Variable = -dofs 2 Displacement
  Calculate Stresses = True
  Displace Mesh = False
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
End
Solver 2
  Equation = "Save"
  Procedure = "SaveData" "SaveLine"
  Filename = "all.dat"
  File Append = False
  Polyline Coordinates(2,2) = {A*np.cos(0.7):.8f} {A*np.sin(0.7):.8f} {B*np.cos(0.7):.8f} {B*np.sin(0.7):.8f}
  Polyline Divisions(1) = {2*NR}
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Normal Force = {-P}
End
Boundary Condition 2
  Target Boundaries(1) = 3
  Displacement 2 = 0
End
Boundary Condition 3
  Target Boundaries(1) = 4
  Displacement 1 = 0
End
""")
    log = run("elmer", "ElmerSolver.exe", ["artery.sif"], d); f = next(os.path.join(q, n) for q, _, fs in os.walk(d) for n in fs if n == "all.dat")
    names = [l.split(":", 1)[1].strip().lower() for l in open(f + ".names") if ":" in l and l.strip()[0].isdigit()]; a = np.loadtxt(f); g = lambda n: a[:, names.index(n)]
    x, y = g("coordinate 1"), g("coordinate 2"); rr = np.hypot(x, y); c, s = x/rr, y/rr
    return rr, g("stress_xx")*s**2 + g("stress_yy")*c**2 - 2*g("stress_xy")*s*c

FENICS = '''
import sys
if sys.platform == "win32":        # build with the free MSYS2 compiler instead of Microsoft's
    import setuptools, distutils.command.build_ext as be, setuptools.command.build_ext as sbe
    for cls in {be.build_ext, sbe.build_ext}:
        def new(self, old=cls.finalize_options): old(self); self.compiler = "mingw32"
        cls.finalize_options = new
    import os
    def one(self, ext, old=be.build_ext.build_extension): os.environ["PATH"] = os.environ["GCC_BIN"] + os.pathsep + os.environ["PATH"]; ext.extra_compile_args = [a.replace("-std:", "-std=") for a in ext.extra_compile_args or []] + ["-D__STDC_NO_COMPLEX__"]; return old(self, ext)
    be.build_ext.build_extension = one
import json, sys, numpy as np, ufl, basix.ufl
from mpi4py import MPI
from dolfinx import mesh, fem
k = json.load(open("in.json")); A, B, E, NU, P = (k[n] for n in ("A", "B", "E", "NU", "P"))
NR, NT = k["NR"], k["NT"]; r = np.linspace(A, B, 2*NR+1); th = np.linspace(0, np.pi/2, 2*NT+1); m = 2*NT+1
XY = np.array([(a*np.cos(t), a*np.sin(t)) for a in r for t in th])
Q = np.array([[(2*i+a)*m + 2*j+b for a, b in ((0, 0), (2, 0), (0, 2), (2, 2), (1, 0), (0, 1), (2, 1), (1, 2), (1, 1))] for i in range(NR) for j in range(NT)], dtype=np.int64)
import dolfinx.jit; dolfinx.jit.DOLFINX_DEFAULT_JIT_OPTIONS["cache_dir"] = ("cache", "keep compiled files here")
dom = mesh.create_mesh(MPI.COMM_WORLD, Q, basix.ufl.element("Lagrange", "quadrilateral", 2, shape=(2,)), XY)
V = fem.functionspace(dom, ("Lagrange", 2, (2,))); form = fem.form; u, v = ufl.TrialFunction(V), ufl.TestFunction(V); mu, la = E/2/(1+NU), E*NU/(1+NU)/(1-2*NU)
eps = lambda w: ufl.sym(ufl.grad(w)); sig = lambda w: 2*mu*eps(w) + la*ufl.tr(eps(w))*ufl.Identity(2)
dom.topology.create_connectivity(1, 2); inner = mesh.locate_entities_boundary(dom, 1, lambda x: np.hypot(x[0], x[1]) < A*1.0001)
ds = ufl.Measure("ds", domain=dom, subdomain_data=mesh.meshtags(dom, 1, np.sort(inner), np.ones(len(inner), dtype=np.int32)))
bcs = []
for axis in (0, 1):
    f = mesh.locate_entities_boundary(dom, 1, lambda x: abs(x[axis]) < 1e-9); bcs.append(fem.dirichletbc(0.0, fem.locate_dofs_topological(V.sub(axis), 1, f), V.sub(axis)))
a = form(ufl.inner(sig(u), eps(v))*ufl.dx); L = form(-P*ufl.dot(ufl.FacetNormal(dom), v)*ds(1))
M = fem.assemble_matrix(a, bcs=bcs); M.scatter_reverse(); b = fem.assemble_vector(L); fem.apply_lifting(b.array, [a], [bcs]); [c.set(b.array) for c in bcs]
w = fem.Function(V); w.x.array[:] = np.linalg.solve(M.to_dense(), b.array)
x = ufl.SpatialCoordinate(dom); r = ufl.sqrt(ufl.dot(x, x)); t = ufl.as_vector((-x[1]/r, x[0]/r)); W = fem.functionspace(dom, ("DG", 1))
pts = W.element.interpolation_points; pts = pts() if callable(pts) else pts
h = fem.Function(W); h.interpolate(fem.Expression(ufl.dot(t, sig(w)*t), pts)); X = W.tabulate_dof_coordinates()
np.savetxt("out.txt", np.c_[np.hypot(X[:, 0], X[:, 1]), h.x.array])
import dolfinx; print("dolfinx", dolfinx.__version__)
'''
def fenicsx():
    import json
    GCC_BIN = WHERE["msys"]          # the compiler must find its own library files first
    d = work("fenicsx"); json.dump(dict(A=A, B=B, E=E, NU=NU, P=P, NR=NR, NT=NT), open(os.path.join(d, "in.json"), "w"))
    open(os.path.join(d, "artery.py"), "w").write(FENICS)
    run("fenicsx", "python.exe", ["artery.py"], d, env={"MKL_THREADING_LAYER": "SEQUENTIAL", "GCC_BIN": GCC_BIN}); a = np.loadtxt(os.path.join(d, "out.txt")); return a[:, 0], a[:, 1]

fig, (ax, bx) = plt.subplots(2, 1, figsize=(7, 6.4), sharex=True, height_ratios=[1.6, 1], constrained_layout=True); rows = []; rr = np.linspace(A, B, 200); ax.plot(rr, lame(rr), color="#222", lw=1.5, label="Lame's formula")
for name, f, c, m in (("CalculiX", calculix, "#1f6fb2", "o"), ("Elmer", elmer, "#3a8f5c", "s"), ("FEniCSx", fenicsx, "#c2452d", "^")):
    q, s = f(); worst = abs(s/lame(q) - 1).max()*100; o = np.argsort(q); q, s = q[o], s[o]; top = np.polyval(np.polyfit(q, s, 4), A)
    rows.append([name, round(top, 1), round(lame(A), 1), round(worst, 2)]); print(f"{name}: stress at the inner wall {top:.1f} kPa, formula {lame(A):.1f} kPa; furthest point is {worst:.2f}% off")
    e = np.unique(np.round(q, 6)); mean = np.array([s[abs(q - x) < 1e-6].mean() for x in e]); k = max(1, len(e)//14)
    ax.plot(e[::k], mean[::k], m, color=c, ms=6, mfc="none", label=name); bx.plot(e, 100*(mean/lame(e) - 1), "-", marker=m, ms=3, lw=1, color=c, label=name)
ax.set(ylabel="Stretching stress (kPa)", title=f"Three programs against the formula, at {PRESSURE_MMHG} mmHg"); ax.legend(frameon=False); bx.axhline(0, color="#222", lw=1); bx.set(xlabel="Distance from the centre of the artery (mm)", ylabel="Difference (%)")
fig.savefig(os.path.join(OUT, "three_solvers.png"), dpi=150)
with open(os.path.join(OUT, "three_solvers.csv"), "w", newline="") as f: csv.writer(f).writerows([["tool", "inner_wall_stress_kPa", "formula_kPa", "worst_difference_%"]] + rows)
