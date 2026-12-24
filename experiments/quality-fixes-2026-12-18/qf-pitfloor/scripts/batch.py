"""Several of this folder's scripts one after the other as one job of the lock.    python -B batch.py '<script> <arguments>' ...      each writes tables' text to the lane's log folder"""
import pathlib
import subprocess
import sys

for a in sys.argv[1:]:
    p = a.split()
    f = pathlib.Path('G:/strehl-work/qf-pitfloor/log') / ('next-' + '-'.join(p).replace('.py', '') + '.txt')
    with open(f, 'w', encoding='utf-8') as o:
        rc = subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name(p[0])), *p[1:]], stdout=o, stderr=subprocess.STDOUT).returncode
    print(a, 'exit', rc, flush=True)
