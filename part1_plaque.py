"""Why does a thin cap make a plaque dangerous?

CadQuery draws a cross-section of an artery with a fatty plaque in its wall.
Gmsh divides it into small triangles. scikit-fem works out the stress when
blood pressure pushes on the inside. It first checks itself on a healthy artery,
where the right answer is known from a formula.
Teaching model with assumed sizes and stiffness. Not for patient care.

CHANGE THESE NUMBERS AND RUN IT AGAIN:
"""
CAPS_UM      = [250, 120, 100, 65]   # fibrous cap thickness to compare, micrometres
PRESSURES    = [120, 180]            # blood pressure, mmHg
INNER_RADIUS = 2.0                   # mm
WALL         = 1.0                   # mm, thickness of the wall at the plaque
CORE_ANGLE   = 45                    # degrees, half-width of the fatty core
# Stiffness in kPa (assumed, simple elastic values)
E_WALL, E_CORE, NU = 600.0, 20.0, 0.45

import csv, math, os
import cadquery as cq, gmsh, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import logging; logging.disable(logging.WARNING)
from skfem import *
from skfem.helpers import sym_grad, ddot, trace, eye, dot
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); os.makedirs(OUT, exist_ok=True); os.chdir(OUT)
R, RO = INNER_RADIUS, INNER_RADIUS + WALL
MMHG = 0.133322                      # kPa

def draw(cap):
    """Half of the cross-section (the other half is a mirror image)."""
    def sector(r0, r1, a0, a1):
        p = lambda r, a: (r*math.cos(math.radians(a)), r*math.sin(math.radians(a))); m = (a0+a1)/2
        return (cq.Workplane("XY").moveTo(*p(r0, a0)).lineTo(*p(r1, a0)).threePointArc(p(r1, m), p(r1, a1))
                .lineTo(*p(r0, a1)).threePointArc(p(r0, m), p(r0, a0)).close().extrude(0.1))
    wall = sector(R, RO, 0, 180)
    ri, ro = R+cap, RO-0.25
    core = sector(ri, ro, 0, CORE_ANGLE)
    return wall.cut(core), core

def mesh(cap):
    wall, core = draw(cap); files = []
    for name, s in (("wall", wall), ("core", core)):
        f = f"{name}_{cap*1000:.0f}um.step"; cq.exporters.export(cq.Workplane(obj=s.faces("<Z").val()), f); files.append(f)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    a = gmsh.model.occ.importShapes(files[0]); b = gmsh.model.occ.importShapes(files[1])
    _, m = gmsh.model.occ.fragment(a, b); gmsh.model.occ.synchronize()
    cset = {t for d, t in m[len(a)] if d == 2} if len(m) > len(a) else set()
    lim = math.radians(CORE_ANGLE+10)
    def size(dim, tag, x, y, z, lc):                    # tiny triangles in the cap, bigger ones elsewhere
        return min(0.12, cap/4 + 0.2*max(0, math.hypot(x, y)-R-cap) + 0.15*max(0, math.atan2(y, x)-lim))
    gmsh.model.mesh.setSizeCallback(size)
    for k in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"): gmsh.option.setNumber("Mesh."+k, 0)
    gmsh.model.mesh.generate(2)
    tags, xyz, _ = gmsh.model.mesh.getNodes(); idx = {int(t): i for i, t in enumerate(tags)}; xy = xyz.reshape(-1, 3)[:, :2]
    T, C = [], []
    for d, t in gmsh.model.getEntities(2):
        _, _, n = gmsh.model.mesh.getElements(2, t); q = [idx[int(v)] for v in n[0]]; T += q; C += [t in cset]*(len(q)//3)
    gmsh.finalize(); T = np.array(T).reshape(-1, 3); u, inv = np.unique(T, return_inverse=True)
    return MeshTri(xy[u].T, inv.reshape(-1, 3).T), np.array(C)

def solve(m, core, e_core=None):
    e = ElementVector(ElementTriP2()); V = Basis(m, e, intorder=4); k0 = V.with_element(ElementTriP0())
    Ee = np.where(core, E_CORE if e_core is None else e_core, E_WALL); lam = Ee*NU/((1+NU)*(1-2*NU)); mu = Ee/(2*(1+NU))
    L, M = k0.interpolate(k0.project(lambda x: 0*x[0])+lam), k0.interpolate(mu.astype(float))
    @BilinearForm
    def K(u, v, w): E = sym_grad(u); return ddot(w["l"]*eye(trace(E), 2)+2*w["m"]*E, sym_grad(v))
    inner = m.facets_satisfying(lambda x: (np.hypot(x[0], x[1]) < (R+RO)/2) & (x[1] > 1e-9), boundaries_only=True)
    @LinearForm
    def f(v, w): return -1.0*dot(w.n, v)               # pressure of 1 kPa on the inside
    b = f.assemble(FacetBasis(m, e, facets=inner)); A = K.assemble(V, l=L, m=M)
    ax = m.facets_satisfying(lambda x: np.abs(x[1]) < 1e-9, boundaries_only=True); D = V.get_dofs(ax).all("u^2")
    left = [int(np.argmin(m.p[0]))]                     # one point held still sideways
    D = np.union1d(D, V.nodal_dofs[0, left]); u = solve_(A, b, D)
    g = sym_grad(V.interpolate(u)); la, mm = lam[:, None], mu[:, None]; tr = g[0, 0]+g[1, 1]
    sx, sy, sxy = la*tr+2*mm*g[0, 0], la*tr+2*mm*g[1, 1], 2*mm*g[0, 1]
    s1 = (sx+sy)/2+np.sqrt(((sx-sy)/2)**2+sxy**2)       # biggest stretching stress
    X = np.array(V.global_coordinates()); return s1, X, V.dx, u, V
def solve_(A, b, D):
    from skfem.utils import condense, solve as sv
    return sv(*condense(A, b, D=D))

# Self-check: same stiffness everywhere = healthy artery, compare with the formula
m, core = mesh(CAPS_UM[0]/1000); s1, X, dx, u, V = solve(m, core, E_WALL); r = np.hypot(X[0], X[1])
exact = R*R/(RO*RO-R*R)*(1+RO*RO/r**2); err = 100*np.abs(s1/exact-1).max()
print(f"Self-check on a healthy artery: largest error {err:.2f}%")
rows, maps = [], []
for um in CAPS_UM:
    cap = um/1000; m, core = mesh(cap); s1, X, dx, u, V = solve(m, core)
    r, th = np.hypot(X[0], X[1]), np.degrees(np.arctan2(X[1], X[0]))
    incap = (~core[:, None]) & (r < R+cap) & (th < CORE_ANGLE); area = dx[incap].sum(); mean = (s1*dx)[incap].sum()/area
    top = np.percentile(s1[incap], 99)
    row = [um, m.t.shape[1]] + [round(k*p*MMHG, 1) for p in PRESSURES for k in (mean, top)]; rows.append(row); maps.append((um, m, core, (s1*dx).sum(1)/dx.sum(1)))
    print(f"Cap {um:3d} um, {m.t.shape[1]} triangles: " + "; ".join(f"{p} mmHg average {mean*p*MMHG:.0f}, highest {top*p*MMHG:.0f} kPa" for p in PRESSURES))
with open("cap_stress.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["cap_um", "triangles"] + [f"{a}_kPa_at_{p}mmHg" for p in PRESSURES for a in ("average", "highest")]); w.writerows(rows)

fig, ax = plt.subplots(figsize=(7, 4.5)); a = np.array(rows, float)
for j, (p, c) in enumerate(zip(PRESSURES, ("#1f6fb2", "#c2452d", "#3a8f5c", "#7a5195"))): ax.plot(a[:, 0], a[:, 2+2*j], "o-", color=c, label=f"{p} mmHg")
ax.set(xlabel="Fibrous cap thickness (micrometres)", ylabel="Average stress in the cap (kPa)", title="The thinner the cap, the higher the stress in it"); ax.set_ylim(0); ax.invert_xaxis(); ax.legend(frameon=False, title="Blood pressure")
fig.tight_layout(); fig.savefig("cap_stress.png", dpi=150)
fig, axs = plt.subplots(1, 2, figsize=(10, 4.2)); p = PRESSURES[0]*MMHG; vmax = np.percentile(maps[-1][3], 99.5)*p
for ax, (um, m, core, s) in zip(axs, (maps[0], maps[-1])):
    for sg in (1, -1): h = ax.tripcolor(m.p[0], sg*m.p[1], m.t.T, facecolors=s*p, cmap="inferno", vmin=0, vmax=vmax)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"{um} micrometre cap")
fig.colorbar(h, ax=axs, label=f"Stretching stress at {PRESSURES[0]} mmHg (kPa)"); fig.savefig("plaque_maps.png", dpi=150, bbox_inches="tight")
print("Saved in results: cap_stress.png, plaque_maps.png, cap_stress.csv")
