"""compare.py, then conds.py, on the same arms under one hold of the lock."""
import subprocess, sys
for s in ('compare.py', 'conds.py'):
    print('#### ' + s, flush=True)
    subprocess.run([sys.executable, '-B', s, *sys.argv[1:]], check=True)
