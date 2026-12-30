"""Finds and starts the stand-alone engineering programs in the tools folder."""
import os, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.environ.get("PLAQUE_TOOLS") or os.path.join(HERE, "tools")
OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
OF = os.path.join(TOOLS, "openfoam", "msys64", "home", "ofuser", "OpenFOAM", "OpenFOAM-v2606"); U = os.path.join(TOOLS, "msys64", "ucrt64", "bin")
FX = os.path.join(TOOLS, "fenicsx")
WHERE = {"openfoam": os.path.join(OF, "platforms", "win64MingwDPInt32Opt", "bin"), "su2": os.path.join(TOOLS, "su2", "bin"), "xyce": os.path.join(TOOLS, "xyce", "bin"),
         "elmer": os.path.join(TOOLS, "elmer", "bin"), "fenicsx": FX, "msys": U}

def work(name):
    """A clean working folder for one program."""
    d = os.path.join(HERE, "work", name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

def run(kind, exe, args=(), cwd=None, timeout=900, text=None, env=None, ok=(0,), extra=()):
    """Run one program and return what it printed. Raises an error if it fails."""
    b = WHERE[kind]; e = dict(os.environ); paths = [b, *extra]
    if kind == "fenicsx": paths += [os.path.join(FX, "Library", "bin"), os.path.join(FX, "Library", "mingw-w64", "bin"), U]
    if kind == "openfoam": e.update(WM_PROJECT="OpenFOAM", WM_PROJECT_VERSION="v2606", WM_PROJECT_DIR=OF, FOAM_SIGFPE="1")
    if kind == "elmer": e["ELMER_HOME"] = os.path.dirname(b)
    e.pop("PYTHONPATH", None); e.pop("PYTHONHOME", None); e["OMP_NUM_THREADS"] = "2"; e.update(env or {})
    w = os.environ.get("PLAQUE_WRAPPER")          # only used when testing on Linux
    if w: e["WINEPATH"] = ";".join("Z:" + os.path.realpath(p).replace("/", "\\") for p in paths)
    else: e["PATH"] = os.pathsep.join(paths + [e.get("SystemRoot", r"C:\Windows") + r"\System32", e.get("PATH", "")])
    r = subprocess.run(([w] if w else []) + [os.path.join(b, exe)] + [str(a) for a in args], cwd=cwd, env=e, input=text, capture_output=True, text=True, errors="replace", timeout=timeout)
    if r.returncode not in ok: raise RuntimeError(f"{exe} stopped with code {r.returncode}:\n" + "\n".join([l for l in (r.stdout + r.stderr).splitlines() if "error" in l.lower()][:8])[:900] + "\n...\n" + (r.stdout + r.stderr)[-500:])
    return r.stdout + r.stderr
