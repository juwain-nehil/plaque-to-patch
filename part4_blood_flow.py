"""What does the plaque do to the blood flow? (OpenSCAD, OpenFOAM, SU2)

OpenSCAD draws the narrowed artery. OpenFOAM and SU2 then each work out the
blood pressure along it, on the same grid, so one checks the other. In the
healthy part before the plaque, the right answer is known (Poiseuille's law).
CHANGE THESE AND RUN IT AGAIN:
"""
NARROWING = 0.50        # how much of the artery's diameter the plaque blocks (0.50 = 50 percent)
SPEED     = 0.15        # average blood speed before the plaque, m/s (assumed)

import csv, os, re, shutil
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from tools import run, work, OUT
if not 0 <= NARROWING <= 0.6: raise SystemExit("Choose a narrowing between 0 and 0.6: beyond that the flow is no longer smooth and this simple model does not hold.")
R, RHO, MU = 2.0e-3, 1060.0, 0.0035       # artery radius (same as part 1), blood density, viscosity
LP, X0, X1 = 8e-3, -16e-3, 64e-3          # plaque length, start and end of the pipe (m); plaque centred at 0
NX, NY = 400, 24
wall = lambda x: np.where(abs(x) < LP/2, R*(1 - NARROWING*(1 + np.cos(2*np.pi*x/LP))/2), R)
slope = 8*MU*SPEED/R**2                   # Poiseuille: pressure lost per metre in a healthy artery
PRESS = 0.00750062                        # Pa to mmHg

def draw():
    d = work("openscad"); xs = np.linspace(-12e-3, 12e-3, 121)*1e3
    inner = [[round(float(wall(x/1e3))*1e3, 4), round(float(x), 4)] for x in xs]
    pts = inner + [[3.0, 12], [3.0, -12]]
    open(os.path.join(d, "artery.scad"), "w").write(f"// Artery cut open to show the plaque, sizes in mm\n$fn = 96;\nrotate([0, 90, 0]) rotate_extrude(angle = 180) polygon({pts});\n")
    run("msys", "openscad.exe", ["-o", "artery.stl", "artery.scad"], d); shutil.copy(os.path.join(d, "artery.stl"), OUT)
    v = np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", open(os.path.join(d, "artery.stl")).read()), float).reshape(-1, 3, 3)
    print(f"OpenSCAD: drew the artery with {len(v)} triangles"); return v

def openfoam():
    d = work("openfoam"); [os.makedirs(os.path.join(d, s)) for s in ("0", "constant", "system")]
    head = lambda c, o: f"FoamFile {{ version 2.0; format ascii; class {c}; object {o}; }}\n"
    put = lambda p, c, body: open(os.path.join(d, p), "w").write(head(c, os.path.basename(p)) + body)
    a = np.radians(1.0); xs = [X0, -LP/2, LP/2, X1]; v = []; n = [round(NX*(xs[i+1]-xs[i])/(X1-X0)) for i in range(3)]
    for x in xs: v += [(x, 0, 0), (x, R*np.cos(a), -R*np.sin(a)), (x, R*np.cos(a), R*np.sin(a))]
    k = lambda i, j: 3*i + j
    blocks = "".join(f"hex ({k(i,0)} {k(i+1,0)} {k(i+1,1)} {k(i,1)} {k(i,0)} {k(i+1,0)} {k(i+1,2)} {k(i,2)}) ({n[i]} {NY} 1) simpleGrading (1 1 1)\n" for i in range(3))
    px = np.linspace(-LP/2, LP/2, 81)[1:-1]
    edge = lambda j, s: f"polyLine {k(1,j)} {k(2,j)} (" + " ".join(f"({x} {float(wall(x))*np.cos(a)} {s*float(wall(x))*np.sin(a)})" for x in px) + ")\n"
    faces = lambda f: " ".join(f(i) for i in range(3))
    put("system/blockMeshDict", "dictionary", "scale 1;\nvertices (" + " ".join(f"({p[0]} {p[1]} {p[2]})" for p in v) + f");\nblocks (\n{blocks});\nedges (\n{edge(1,-1)}{edge(2,1)});\nboundary (\n"
        f"inlet {{ type patch; faces (({k(0,0)} {k(0,2)} {k(0,1)} {k(0,0)})); }}\noutlet {{ type patch; faces (({k(3,0)} {k(3,1)} {k(3,2)} {k(3,0)})); }}\n"
        f"wall {{ type wall; faces ({faces(lambda i: f'({k(i,1)} {k(i,2)} {k(i+1,2)} {k(i+1,1)})')}); }}\n"
        f"front {{ type wedge; faces ({faces(lambda i: f'({k(i,0)} {k(i+1,0)} {k(i+1,2)} {k(i,2)})')}); }}\nback {{ type wedge; faces ({faces(lambda i: f'({k(i,0)} {k(i,1)} {k(i+1,1)} {k(i+1,0)})')}); }}\n"
        f"axis {{ type empty; faces ({faces(lambda i: f'({k(i,0)} {k(i+1,0)} {k(i+1,0)} {k(i,0)})')}); }}\n);\n")
    put("system/controlDict", "dictionary", "application simpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 700; deltaT 1; writeControl timeStep; writeInterval 700; writeFormat ascii; writePrecision 10; runTimeModifiable false;\n")
    put("system/fvSchemes", "dictionary", "ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; } divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U); div((nuEff*dev2(T(grad(U))))) Gauss linear; }\nlaplacianSchemes { default Gauss linear corrected; } interpolationSchemes { default linear; } snGradSchemes { default corrected; }\n")
    put("system/fvSolution", "dictionary", "solvers { p { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 0.05; } U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol 0.1; } }\n"
        "SIMPLE { nNonOrthogonalCorrectors 0; consistent yes; } relaxationFactors { equations { U 0.9; } }\n")
    put("constant/transportProperties", "dictionary", f"transportModel Newtonian; nu {MU/RHO};\n"); put("constant/turbulenceProperties", "dictionary", "simulationType laminar;\n")
    w = "front { type wedge; } back { type wedge; } axis { type empty; }"
    put("0/U", "volVectorField", f"dimensions [0 1 -1 0 0 0 0]; internalField uniform ({SPEED} 0 0);\nboundaryField {{ inlet {{ type exprFixedValue; value uniform ({SPEED} 0 0); valueExpr \"vector({2*SPEED}*(1 - sqr(pos().y()/{R*np.cos(a)})), 0, 0)\"; }}\noutlet {{ type zeroGradient; }} wall {{ type noSlip; }} {w} }}\n")
    put("0/p", "volScalarField", f"dimensions [0 2 -2 0 0 0 0]; internalField uniform 0;\nboundaryField {{ inlet {{ type zeroGradient; }} outlet {{ type fixedValue; value uniform 0; }} wall {{ type zeroGradient; }} {w} }}\n")
    run("openfoam", "blockMesh.exe", cwd=d); log = run("openfoam", "simpleFoam.exe", cwd=d); left = float(re.findall(r"Solving for p, Initial residual = (\S+),", log)[-1])
    run("openfoam", "postProcess.exe", ["-func", "writeCellCentres", "-latestTime"], cwd=d)
    last = max((t for t in os.listdir(d) if t.isdigit()), key=int)
    def field(f, vec=False):
        s = open(os.path.join(d, last, f)).read(); s = s[s.index("internalField"):]; m = re.search(r"\n(\d+)\s*\n\(\n(.*?)\n\)", s, re.S)
        return np.array(m.group(2).replace("(", " ").replace(")", " ").split(), float).reshape(int(m.group(1)), -1).squeeze()
    p, c, u = field("p")*RHO, field("C"), field("U"); out = []; at = 0
    for m in n: out.append(np.arange(at, at + m)); at += m*NY           # first row of each block is next to the axis
    i = np.concatenate(out); print(f"OpenFOAM: leftover error {left:.0e}, fastest blood {u[:,0].max():.2f} m/s"); return c[i, 0], p[i], c, u[:, 0]

def su2():
    d = work("su2"); x = np.linspace(X0, X1, NX+1); s = np.linspace(0, 1, NY+1); nid = lambda i, j: i*(NY+1) + j
    pt = [(xi, float(wall(xi))*sj) for xi in x for sj in s]
    f = open(os.path.join(d, "artery.su2"), "w"); f.write(f"NDIME= 2\nNELEM= {NX*NY}\n"); q = 0
    for i in range(NX):
        for j in range(NY): f.write(f"9 {nid(i,j)} {nid(i+1,j)} {nid(i+1,j+1)} {nid(i,j+1)} {q}\n"); q += 1
    f.write(f"NPOIN= {len(pt)}\n" + "".join(f"{a:.12e} {b:.12e} {i}\n" for i, (a, b) in enumerate(pt)) + "NMARK= 4\n")
    for name, e in (("inlet", [(nid(0,j), nid(0,j+1)) for j in range(NY)]), ("outlet", [(nid(NX,j), nid(NX,j+1)) for j in range(NY)]), ("axis", [(nid(i,0), nid(i+1,0)) for i in range(NX)]), ("wall", [(nid(i,NY), nid(i+1,NY)) for i in range(NX)])):
        f.write(f"MARKER_TAG= {name}\nMARKER_ELEMS= {len(e)}\n" + "".join(f"3 {a} {b}\n" for a, b in e))
    f.close()
    open(os.path.join(d, "inlet.dat"), "w").write(f"NMARK= 1\nMARKER_TAG= inlet\nNROW= {NY+1}\nNCOL= 6\n" + "".join(f"{X0:.12e} {R*sj:.12e} 300.0 {2*SPEED*(1-sj*sj):.12e} 1.0 0.0\n" for sj in s))
    open(os.path.join(d, "artery.cfg"), "w").write(f"""SOLVER= INC_NAVIER_STOKES
KIND_TURB_MODEL= NONE
AXISYMMETRIC= YES
INC_DENSITY_MODEL= CONSTANT
INC_DENSITY_INIT= {RHO}
INC_VELOCITY_INIT= ( {SPEED}, 0.0, 0.0 )
INC_NONDIM= DIMENSIONAL
VISCOSITY_MODEL= CONSTANT_VISCOSITY
MU_CONSTANT= {MU}
MARKER_HEATFLUX= ( wall, 0.0 )
MARKER_SYM= ( axis )
INC_INLET_TYPE= VELOCITY_INLET
MARKER_INLET= ( inlet, 300.0, {SPEED}, 1.0, 0.0, 0.0 )
SPECIFIED_INLET_PROFILE= YES
INLET_FILENAME= inlet.dat
INC_OUTLET_TYPE= PRESSURE_OUTLET
MARKER_OUTLET= ( outlet, 0.0 )
NUM_METHOD_GRAD= GREEN_GAUSS
CONV_NUM_METHOD_FLOW= FDS
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= NONE
TIME_DISCRE_FLOW= EULER_IMPLICIT
CFL_NUMBER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-3
LINEAR_SOLVER_ITER= 15
ITER= 4000
CONV_FIELD= RMS_PRESSURE
CONV_RESIDUAL_MINVAL= -10
MESH_FILENAME= artery.su2
MESH_FORMAT= SU2
TABULAR_FORMAT= CSV
OUTPUT_FILES= ( RESTART_ASCII )
RESTART_FILENAME= flow.csv
SCREEN_WRT_FREQ_INNER= 100
""")
    run("su2", "SU2_CFD.exe", ["artery.cfg"], d); r = list(csv.reader(open(os.path.join(d, "flow.csv")))); h = [c.strip().strip('"') for c in r[0]]
    a = np.array([[float(c) for c in l] for l in r[1:] if len(l) == len(h)]); g = lambda n: a[:, h.index(n)]; m = g("y") < 1e-9; o = np.argsort(g("x")[m])
    print(f"SU2: fastest blood {g('Velocity_x').max():.2f} m/s"); return g("x")[m][o], g("Pressure")[m][o]

tri = draw(); xo, po, cells, speed = openfoam(); xs, ps = su2()
# self-check in the healthy stretch before the plaque, and pressure lost across the plaque
healthy = lambda x, p: -np.polyfit(x[(x > -14e-3) & (x < -8e-3)], p[(x > -14e-3) & (x < -8e-3)], 1)[0]
lost = lambda x, p: (np.interp(-8e-3, x, p) - np.interp(56e-3, x, p) - slope*64e-3)*PRESS
rows = []
for n, x, p in (("OpenFOAM", xo, po), ("SU2", xs, ps)):
    e = 100*(healthy(x, p)/slope - 1); rows.append([n, round(e, 1), round(lost(x, p), 3)]); print(f"{n}: healthy artery is {e:+.1f}% from Poiseuille's law; the plaque costs an extra {lost(x, p):.3f} mmHg")
with open(os.path.join(OUT, "blood_flow.csv"), "w", newline="") as f: csv.writer(f).writerows([["tool", "difference_from_formula_%", "extra_pressure_lost_mmHg"]] + rows)

from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(9, 5), dpi=200); ax = fig.add_subplot(projection="3d"); nrm = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
sh = 0.45 + 0.55*abs(nrm @ np.array([0.25, -0.35, 0.9])); ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[0.80*sh, 0.36*sh, 0.32*sh, np.ones(len(sh))]))
lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0); ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2])); ax.set_box_aspect(hi-lo, zoom=1.5); ax.set_axis_off()
side = np.argmin(hi-lo); ax.view_init(*((62, -90) if lo[2] >= -0.1 else (-62, -90))); fig.canvas.draw(); px = np.asarray(fig.canvas.buffer_rgba())[..., :3]; plt.close(fig)
r, c = np.where((px < 250).any(2)); plt.imsave(os.path.join(OUT, "artery_3d.png"), px[r.min():r.max()+1, c.min():c.max()+1].copy())
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7, 5.6), sharex=True, height_ratios=[1, 1.7], constrained_layout=True)
t = a1.tricontourf(cells[:, 0]*1e3, cells[:, 1]*1e3, speed, 30, cmap="viridis"); a1.tricontourf(cells[:, 0]*1e3, -cells[:, 1]*1e3, speed, 30, cmap="viridis"); w = np.linspace(X0, X1, 600)
for s in (1, -1): a1.fill_between(w*1e3, s*wall(w)*1e3, s*2.6, color="#d9a7a0")
a1.set(ylabel="mm", title=f"Blood speeds up through the {NARROWING*100:.0f}% narrowing (OpenFOAM)", ylim=(-2.6, 2.6)); fig.colorbar(t, ax=a1, label="Speed (m/s)")
a2.plot(xo*1e3, po*PRESS, color="#1f6fb2", lw=3, label="OpenFOAM"); a2.plot(xs*1e3, ps*PRESS, "--", color="#c2452d", lw=1.8, label="SU2"); a2.plot(w*1e3, slope*(X1-w)*PRESS, ":", color="#777", label="Healthy artery (formula)")
a2.set(xlabel="Distance along the artery (mm), plaque at 0", ylabel="Pressure above the outlet (mmHg)", title="Two programs, the same answer"); a2.legend(frameon=False); fig.savefig(os.path.join(OUT, "blood_flow.png"), dpi=150)
