"""python runexe.py <program> [args ...]: run a program so that lockrun.py's `scan` can hold the lock for it."""
import subprocess
import sys
r = subprocess.run(sys.argv[1:])
print('exit', r.returncode, flush=True)
sys.exit(r.returncode)
