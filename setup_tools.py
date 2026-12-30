"""Puts the stand-alone engineering programs into the tools folder. No administrator rights, nothing outside this folder.

Everything comes from the projects' own sites or official package collections:
MSYS2 (OpenSCAD, CalculiX, Quantum ESPRESSO, ngspice, Verilator, Yosys, KiCad, a C++ compiler, 7-Zip),
openfoam.com, github.com/su2code, CSC (Elmer), Sandia (Xyce), conda-forge (FEniCSx).
"""
import hashlib, os, shutil, subprocess, sys, time, zipfile
H = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(H, "tools"); D = os.path.join(T, "downloads"); os.makedirs(D, exist_ok=True)
M = os.path.join(T, "msys64"); U = os.path.join(M, "ucrt64", "bin"); have = lambda *p: os.path.exists(os.path.join(T, *p))
def say(s): print(s, flush=True)
def get(url, name, sha=None):
    p = os.path.join(D, name)
    if not os.path.exists(p): subprocess.run(["curl.exe", "-L", "--fail", "--silent", "--show-error", "--retry", "3", "-o", p + ".part", url], check=True); os.replace(p + ".part", p)
    if sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        if h.hexdigest() != sha: os.remove(p); raise RuntimeError(f"{name} is not the file this project was tested with, so it was deleted")
    return p
def quiet(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", **k)
    if r.returncode: raise RuntimeError((r.stdout + r.stderr)[-1200:])
    return r.stdout
def bash(c): return quiet([os.path.join(M, "usr", "bin", "bash.exe"), "-lc", c], env=dict(os.environ, MSYSTEM="UCRT64", CHERE_INVOKING="1", HOME=os.path.join(M, "home", "patch")))
def unpack(archive, to, *only): quiet([os.path.join(U, "7z.exe"), "x", "-y", "-o" + to, archive, *only])

def msys2():
    if all(os.path.exists(os.path.join(U, x)) for x in ("7z.exe", "g++.exe", "openscad.exe", "ccx.exe", "pw.exe", "ngspice_con.exe", "verilator_bin.exe", "yosys.exe", "kicad-cli.exe")): return
    if not os.path.exists(os.path.join(M, "usr", "bin", "pacman.exe")):
        quiet([get("https://github.com/msys2/msys2-installer/releases/download/nightly-x86_64/msys2-base-x86_64-latest.sfx.exe", "msys2.sfx.exe"), "-y", "-o" + T]); os.makedirs(os.path.join(M, "home", "patch"), exist_ok=True); bash("true")
    if not os.path.exists(os.path.join(M, "home", "patch", "keys_ready")):         # the keys pacman uses to check every package
        bash("gpgconf --homedir /etc/pacman.d/gnupg --kill all; rm -rf /etc/pacman.d/gnupg; pacman-key --init && pacman-key --populate msys2 && touch ~/keys_ready")
    for n in range(3):
        try: bash("pacman -Sy --noconfirm --needed --disable-download-timeout " + " ".join("mingw-w64-ucrt-x86_64-" + p for p in ("7zip", "gcc", "openscad", "calculix-ccx", "quantum-espresso", "ngspice", "verilator", "yosys", "kicad"))); break
        except RuntimeError:
            if n == 2: raise
            time.sleep(5)
    bash("pacman -Scc --noconfirm")
def openfoam():
    if have("openfoam", "msys64", "home", "ofuser", "OpenFOAM", "OpenFOAM-v2606", "platforms", "win64MingwDPInt32Opt", "bin", "simpleFoam.exe"): return
    e = get("https://dl.openfoam.com/source/v2606/OpenFOAM-v2606-windows-mingw.exe", "openfoam.exe", "020321d58b42e1d2ad0b616cdde17f92503608edd902388fb8c73e94e9cb1e25"); unpack(e, D, "msys64.7z")
    base = "msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/"; unpack(os.path.join(D, "msys64.7z"), os.path.join(T, "openfoam"), base + "platforms", base + "etc")
    b = os.path.join(T, "openfoam", *base.strip("/").split("/"), "platforms", "win64MingwDPInt32Opt", "bin"); shutil.copy(os.path.join(b, "libPstream.dll-dummy"), os.path.join(b, "libPstream.dll"))    # the version that needs no Microsoft MPI
def su2():
    if have("su2", "bin", "SU2_CFD.exe"): return
    z = get("https://github.com/su2code/SU2/releases/download/v8.3.0/SU2-v8.3.0-win64.zip", "su2.zip", "1c4f953b130efa9eebcd825b8f881d630e68227ea9ef2986ebff0c41dcc2cb73"); zipfile.ZipFile(z).extractall(D); zipfile.ZipFile(os.path.join(D, "win64.zip")).extractall(os.path.join(T, "su2"))
def elmer():
    if have("elmer", "bin", "ElmerSolver.exe"): return
    z = get("https://www.nic.funet.fi/pub/sci/physics/elmer/bin/windows/ElmerFEM-nogui-nompi-Windows-AMD64.zip", "elmer.zip", "e9072fe8db3c15ae3bef36e3f6d5ac59241376002b1d78eb171c9242756b1fc8"); x = os.path.join(D, "elmer"); zipfile.ZipFile(z).extractall(x); shutil.move(os.path.join(x, os.listdir(x)[0]), os.path.join(T, "elmer"))
def xyce():
    if have("xyce", "bin", "Xyce.exe"): return
    z = get("https://xyce.sandia.gov/download/2000/", "xyce.zip", "e3073b6335a43ecc732f56944806005c99b1a378c7d21e293779ae05453b955a"); f = zipfile.ZipFile(z); f.extractall(D); unpack(os.path.join(D, f.namelist()[0]), os.path.join(T, "xyce"))
def fenicsx():
    if have("fenicsx", "Lib", "site-packages", "dolfinx") or have("fenicsx", "lib", "python3.12", "site-packages", "dolfinx"): return
    m = get("https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-win-64.exe", "micromamba.exe"); shutil.rmtree(os.path.join(T, "fenicsx"), ignore_errors=True)
    quiet([m, "create", "-y", "-q", "-r", os.path.join(D, "mm"), "-p", os.path.join(T, "fenicsx"), "--no-rc", "--override-channels", "-c", "conda-forge", "python=3.12", "fenics-dolfinx"])
bad = 0
for n, f in (("SU2", su2), ("Elmer", elmer), ("FEniCSx", fenicsx), ("MSYS2 collection (OpenSCAD, CalculiX, Quantum ESPRESSO, ngspice, Verilator, Yosys, KiCad)", msys2), ("OpenFOAM", openfoam), ("Xyce", xyce)):
    t = time.time(); say(f"Getting {n} ...")
    try: f(); say(f"Ready: {n} ({time.time()-t:.0f} s)")
    except Exception as e: bad += 1; say(f"FAILED: {n}: {e}")
if not bad: shutil.rmtree(D, ignore_errors=True)
sys.exit(bad)
