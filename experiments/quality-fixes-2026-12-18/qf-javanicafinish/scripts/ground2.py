"""groundfit on pass 1 (control) and on one more master, writing that one's recipe: python ground2.py <master> <recipe in> <recipe out>"""
import pathlib
import subprocess
import sys

for a in (['C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/master.tiff'], sys.argv[1:]):
    print('>', a[0], flush=True)
    subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name('groundfit.py')), *a], check=True)
