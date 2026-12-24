"""Develops <subject>-<arm> pictures one after the other: python batch-dev.py <recipe> <master> <out> [<recipe> <master> <out> ...]"""
import subprocess,sys,pathlib
a=sys.argv[1:]
for r,m,o in zip(a[::3],a[1::3],a[2::3]):
    if pathlib.Path(o).exists(): continue
    c=subprocess.run([sys.executable,'C:/strehl-scratch/impl/qf-review-glintring/dev.py',r,m,o]).returncode
    if c: sys.exit(c)
