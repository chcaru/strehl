"""Several folds in one hold of the lock.    under lane.py:    python -B batch.py <file: a line of folds.py arguments each>"""
import pathlib
import subprocess
import sys
bad = 0
for line in open(sys.argv[1]):
    if line.strip():
        bad |= subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name('folds.py')), *line.split()]).returncode
sys.exit(bad)
