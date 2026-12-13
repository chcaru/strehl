"""Lane restore-gear, R3: round 3's readings 1 (the leak on ground tiles) and 2 (the ring beside glints) on engine
renders, each restored render against the same capture's unrestored one (`r3_settle.py engine`, imported unchanged;
its results folder pointed at results/round8).

  python ring8.py <restored>:<unrestored>:<fc> [...]  > results/round8/ring.txt

fc: the DERIVED physical cutoff of the stack (restoration.md R1): product 0.42, E1 0.39, n1 0.39.
Ring reading: glint cores = green at least 16 x the local body; the annulus 3 to 8 px outside them; the share of
annulus samples darkened below half the unrestored. Round 3's bound: today's engine render (product 4.1 %, E1 2.5 %);
the brief's 8.1 % is round 3's plain-filter reading of today on E1.
Failing input (the reading must see a ring): round 3 showed B5 at a cutoff 15 % low reads 3.9 % against 0.15 % at the
gear value; here the placebo renders (a wrong aperture) are read the same way.
"""
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('r3', HERE / 'r3_settle.py')
r3 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(r3)
r3.RES = HERE.parents[0] / 'results' / 'round8'
r3.RES.mkdir(parents=True, exist_ok=True)

for arg in sys.argv[1:]:
    restored, unrestored, fc = arg.split(':')
    r3.cmd_engine(restored, unrestored, float(fc))
