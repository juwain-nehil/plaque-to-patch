# From plaque to patch

**Dr Juwain Nehil** · MBBS, junior resident in Pathology and Laboratory Medicine, AIIMS Kalyani

A learning project that follows one medical story through nineteen free engineering and science programs. A plaque narrows an artery, a stent metal holds it open, and a patch on the skin listens to the heart. Wherever possible, one program checks another, or both are checked against a known formula.

![Blood flow through a 50% narrowing](results/blood_flow.png)

| Part | Question | Programs | Check |
|---|---|---|---|
| 1 | Why is a thin plaque cap dangerous? | CadQuery, Gmsh, scikit-fem | Healthy artery against the exact formula |
| 2 | How stiff is a stent metal? | pymatgen, ASE, LAMMPS | Two atom models against the measured value |
| 3 | How long does the patch battery last? | PyBaMM | |
| 4 | What does the plaque do to blood flow? | OpenSCAD, OpenFOAM, SU2 | Two flow programs against each other and Poiseuille's law |
| 5 | Can we trust the stress numbers? | CalculiX, Elmer, FEniCSx | Three programs against Lamé's formula |
| 6 | Platinum from its electrons | Quantum ESPRESSO | Against part 2 and the measured value |
| 7 | Can the patch hear the heart through noise? | ngspice, Xyce | Two circuit programs against the filter formula |
| 8 | A small chip that counts heartbeats | Verilator, Yosys | Reads the ECG made in part 7 |
| 9 | The circuit board | KiCad | KiCad's own design rule check |

## Results

- **Cap stress:** at 120 mmHg, the average stress rises from 80 kPa with a 250 micrometre cap to 179 kPa with a 65 micrometre cap.
- **Blood flow:** a 50% narrowing speeds the blood up to 0.76 m/s and costs about 1 mmHg of extra pressure. OpenFOAM and SU2 agree within about 2%.
- **Stress programs:** CalculiX, Elmer and FEniCSx are all within 0.4% of the exact formula.
- **Platinum stiffness:** 278 GPa (ASE), 283 GPa (LAMMPS) and 249 GPa (Quantum ESPRESSO). Measured: about 280 GPa.
- **ECG circuit:** ngspice and Xyce are within 0.05% of the filter formula.
- **Heartbeat chip:** reads 71 beats per minute from an ECG made at 72, using 321 logic gates and 111 bits of memory.
- **Circuit board:** 12 parts on 34 by 20 mm, with no design rule errors in KiCad.

![Three stress programs against the formula](results/three_solvers.png)

![ECG before and after the circuit](results/ecg_circuit.png)

![The chip marks each heartbeat](results/heartbeat_chip.png)

![The circuit board](results/circuit_board.svg)

## Run it (Windows 10 or 11, no administrator rights)

1. Double-click `RUN_ME.bat`. It sets up Python tools inside this folder and runs the parts it can.
2. Double-click `FIX_LAMMPS.bat` to add the stand-alone LAMMPS program.
3. Double-click `RUN_EVERYTHING.bat`. The first time, it downloads the other programs (over 1 GB; about 9 GB on disk) from their own sites, then runs all nine parts and opens the report.

Each part has a few numbers at the top to change, such as the cap thickness, the narrowing or the heart rate. `RUN_ONE_PART.bat` runs a single part again.

## Limits

- Sizes, tissue stiffness, blood speed and patch currents are assumed. Real artery tissue is not this simple, and real stents are alloys.
- The flow is steady and smooth, not pulsing. The ECG is made up. The board has not been built.
- Most parts share a story, not data; the chip does read the circuit's output.
- For learning only. Not a medical device and not for patient care.

The platinum data file used in part 6 is from the [GBRV library](https://www.physics.rutgers.edu/gbrv/) and is downloaded when needed.
