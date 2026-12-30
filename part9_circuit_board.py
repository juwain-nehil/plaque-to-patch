"""The circuit board for the patch (KiCad)

Lays out the ECG circuit from part 7 on a small board, draws the copper
tracks, and asks KiCad to check it and make the files a factory would need.
CHANGE THIS AND RUN IT AGAIN:
"""
TRACK_MM = 0.25           # width of the copper tracks (0.15 to 0.4)

import csv, heapq, json, os, re, shutil, uuid
import numpy as np
from tools import run, work, OUT
if not 0.15 <= TRACK_MM <= 0.4: raise SystemExit("Choose a track width between 0.15 and 0.4 mm.")
W, H, STEP, GAP = 34.0, 20.0, 0.25, 0.2       # board size, routing grid and clearance (mm)
X0, Y0 = 100.0, 80.0                          # where the board sits on KiCad's page
# part: (x, y, turned, value, nets); the values are the ones simulated in part 7
TWO = {"C1": (8.0, 5.0, 0, "1uF", ("SKIN", "HP")), "R1": (12.5, 5.0, 90, "330k", ("HP", "VREF")), "R2": (12.5, 15.0, 0, "1k", ("VREF", "FB")), "R3": (17.5, 15.0, 0, "499k", ("FB", "AMP")),
       "R4": (22.5, 15.0, 0, "39k", ("AMP", "LP1")), "C2": (26.5, 12.5, 90, "100nF", ("LP1", "GND")), "R5": (25.0, 4.5, 0, "39k", ("BUF", "OUT")), "C3": (28.5, 6.5, 90, "100nF", ("OUT", "GND")), "C4": (18.0, 4.0, 0, "100nF", ("VCC", "GND"))}
U1 = (18.5, 9.5, ("AMP", "FB", "HP", "GND", "LP1", "BUF", "BUF", "VCC"))        # two amplifiers in one chip (SOIC-8)
J1, J2 = (3.0, 5.5, ("SKIN", "VREF", "VCC", "GND")), (31.5, 9.0, ("OUT", "GND"))  # connectors
NETS = ["", "SKIN", "HP", "VREF", "FB", "AMP", "LP1", "BUF", "OUT", "VCC", "GND"]; uid = lambda: str(uuid.uuid4())
pads, parts = [], []                          # pad: x, y, half width, half height, net, through-hole?
def part(ref, value, x, y, ps, outline):
    s = f'(footprint "patch:{ref[0]}" (layer "F.Cu") (uuid "{uid()}") (at {X0+x} {Y0+y})\n(property "Reference" "{ref}" (at 0 {-outline[1]-0.9} 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))\n(property "Value" "{value}" (at 0 {outline[1]+0.9} 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
    s += f'(fp_rect (start {-outline[0]} {-outline[1]}) (end {outline[0]} {outline[1]}) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") (uuid "{uid()}"))\n'
    for n, (px, py, pw, ph, net, hole) in enumerate(ps, 1):
        kind = f'thru_hole circle (at {px} {py}) (size {pw} {ph}) (drill 1) (layers "*.Cu" "*.Mask")' if hole else f'smd rect (at {px} {py}) (size {pw} {ph}) (layers "F.Cu" "F.Paste" "F.Mask")'
        s += f'(pad "{n}" {kind} (net {NETS.index(net)} "{net}") (uuid "{uid()}"))\n'; pads.append((x+px, y+py, pw/2, ph/2, net, hole))
    parts.append(s + ")")
for ref, (x, y, turn, value, (a, b)) in TWO.items(): part(ref, value, x, y, [(0, -0.95, 1.4, 1.0, a, 0), (0, 0.95, 1.4, 1.0, b, 0)] if turn else [(-0.95, 0, 1.0, 1.4, a, 0), (0.95, 0, 1.0, 1.4, b, 0)], (0.95, 1.7) if turn else (1.7, 0.95))
n = U1[2]; part("U1", "dual op-amp", U1[0], U1[1], [(-2.475, -1.905+1.27*i, 1.9, 0.6, n[i], 0) for i in range(4)] + [(2.475, 1.905-1.27*i, 1.9, 0.6, n[4+i], 0) for i in range(4)], (3.7, 2.7))
for ref, value, (x, y, ns) in (("J1", "skin, reference, power, ground", J1), ("J2", "output, ground", J2)): part(ref, value, x, y, [(0, 2.54*i, 1.7, 1.7, k, 1) for i, k in enumerate(ns)], (1.3, 1.3 + 2.54*(len(ns)-1)))

# A simple automatic router: find the cheapest path for each connection on a two-layer grid
NX, NY = int(W/STEP)+1, int(H/STEP)+1; gx, gy = np.meshgrid(np.arange(NX)*STEP, np.arange(NY)*STEP, indexing="ij"); tracks, vias = [], []; VIA = 0.6
def blocked(net, half):
    """Grid points where copper of this net would come too close to something else."""
    B = np.zeros((2, NX, NY), bool); e = 0.5 + half; B[:, (gx < e) | (gx > W-e) | (gy < e) | (gy > H-e)] = True; r = half + GAP + 0.02
    for x, y, w, h, k, hole in pads:
        if k != net:
            q = np.hypot(np.maximum(abs(gx-x)-w, 0), np.maximum(abs(gy-y)-h, 0)) < r if not hole else np.hypot(gx-x, gy-y) < w + r; B[0] |= q
            if hole: B[1] |= q
    for l, x1, y1, x2, y2, k in tracks:
        if k != net: d = max(x2-x1, 0)**2 + (y2-y1)**2 or (x2-x1)**2 + (y2-y1)**2; L = (x2-x1)**2 + (y2-y1)**2; u = np.clip(((gx-x1)*(x2-x1) + (gy-y1)*(y2-y1))/L, 0, 1) if L else 0; B[l] |= np.hypot(gx-x1-u*(x2-x1), gy-y1-u*(y2-y1)) < r + TRACK_MM/2
    for x, y, k in vias:
        if k != net: B[:, np.hypot(gx-x, gy-y) < r + VIA/2] = True
    return B
def cells(p):
    m = np.argwhere(np.hypot(gx-p[0], gy-p[1]) < 0.4 if p[5] else (abs(gx-p[0]) <= p[2]-0.1) & (abs(gy-p[1]) <= p[3]-0.1)); return [(l, i, j) for i, j in m for l in ((0, 1) if p[5] else (0,))]
def connect(net):
    todo = [p for p in pads if p[4] == net]; tree = set(cells(todo.pop(0))); B, V = blocked(net, TRACK_MM/2), blocked(net, VIA/2); V = V[0] | V[1]
    for x, y, w, h, k, hole in pads: V |= (abs(gx-x) < w+VIA/2+0.1) & (abs(gy-y) < h+VIA/2+0.1)       # no holes in pads
    while todo:
        goal = {c: p for p in todo for c in cells(p)}; D = {c: 0.0 for c in tree}; P = {}; Q = [(0.0, c) for c in tree]; heapq.heapify(Q); end = None
        while Q:
            d, c = heapq.heappop(Q)
            if d > D[c]: continue
            if c in goal: end = c; break
            l, i, j = c; nxt = [((l, i+a, j+b), 1.0 if not (a and b) else 1.42) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b] + ([((1-l, i, j), 12.0)] if not V[i, j] else [])
            for m, w in nxt:
                if 0 <= m[1] < NX and 0 <= m[2] < NY and not B[m] and d + w < D.get(m, 1e9): D[m] = d + w; P[m] = c; heapq.heappush(Q, (d + w, m))
        if end is None: return False
        todo.remove(goal[end]); path = [end]
        while path[-1] in P: path.append(P[path[-1]])
        tree |= set(path) | set(cells(goal[end])); k = 0
        while k < len(path)-1:
            a, b = path[k], path[k+1]
            if a[0] != b[0]: vias.append((a[1]*STEP, a[2]*STEP, net)); k += 1; continue
            s = (b[1]-a[1], b[2]-a[2]); m = k+1
            while m < len(path)-1 and path[m+1][0] == a[0] and (path[m+1][1]-path[m][1], path[m+1][2]-path[m][2]) == s: m += 1
            tracks.append((a[0], a[1]*STEP, a[2]*STEP, path[m][1]*STEP, path[m][2]*STEP, net)); k = m
    return True
order = ["HP", "FB", "BUF", "LP1", "AMP", "SKIN", "OUT", "VREF", "VCC", "GND"]
for attempt in range(40):                     # if one connection gets stuck, do it earlier next time
    tracks.clear(); vias.clear(); stuck = next((k for k in order if not connect(k)), None)
    if stuck is None: break
    order.remove(stuck); order.insert(0, stuck)
else: raise SystemExit("The router could not connect everything: try a thinner track.")

d = work("kicad"); f = "patch.kicad_pcb"; q = lambda x, y: f"{X0+x:.4f} {Y0+y:.4f}"
layers = '(0 "F.Cu" signal) (2 "B.Cu" signal) (9 "F.Adhes" user) (11 "B.Adhes" user) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user)'
open(os.path.join(d, f), "w").write(f'(kicad_pcb (version 20241229) (generator "patch_project") (generator_version "9.0") (general (thickness 1.6)) (paper "A4")\n(layers {layers})\n(setup (pad_to_mask_clearance 0))\n' + "".join(f'(net {i} "{k}")\n' for i, k in enumerate(NETS)) + "\n".join(parts) + "\n"
    + f'(gr_rect (start {q(0, 0)}) (end {q(W, H)}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid "{uid()}"))\n(gr_text "ECG patch (learning project)" (at {q(W/2, 18.7)} 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.9 0.9) (thickness 0.14))))\n'
    + "".join(f'(segment (start {q(a, b)}) (end {q(c, e)}) (width {TRACK_MM}) (layer "{("F.Cu", "B.Cu")[l]}") (net {NETS.index(k)}) (uuid "{uid()}"))\n' for l, a, b, c, e, k in tracks)
    + "".join(f'(via (at {q(x, y)}) (size {VIA}) (drill 0.3) (layers "F.Cu" "B.Cu") (net {NETS.index(k)}) (uuid "{uid()}"))\n' for x, y, k in vias) + ")\n")
k = lambda *a: run("msys", "kicad-cli.exe", a, d)
k("pcb", "drc", "--severity-error", "--format", "json", "-o", "check.json", f); c = json.load(open(os.path.join(d, "check.json"))); bad, open_ = c["violations"], c["unconnected_items"]
for v in (bad + open_)[:6]: print("KiCad found:", v["description"])
k("pcb", "export", "gerbers", "-o", "factory/", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,Edge.Cuts", f); k("pcb", "export", "drill", "-o", "factory/", f); k("pcb", "export", "svg", "-o", "board.svg", "-l", "B.Cu,F.Cu,F.Mask,F.SilkS,Edge.Cuts", "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet", f)
shutil.copy(os.path.join(d, "board.svg"), os.path.join(OUT, "circuit_board.svg")); shutil.copy(os.path.join(d, f), os.path.join(OUT, "circuit_board.kicad_pcb")); files = len(os.listdir(os.path.join(d, "factory")))
mm = sum(np.hypot(t[3]-t[1], t[4]-t[2]) for t in tracks); print(f"KiCad: {len(TWO)+3} parts on a {W:.0f} by {H:.0f} mm board, {mm:.0f} mm of track; {len(bad)} rule errors, {len(open_)} missing connections; made {files} factory files")
with open(os.path.join(OUT, "circuit_board.csv"), "w", newline="") as h: csv.writer(h).writerows([["parts", "track_mm", "rule_errors", "missing_connections", "factory_files"], [len(TWO)+3, round(mm), len(bad), len(open_), files]])
