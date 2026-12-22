"""qf-unionnoise: one script of this folder after another, inside one hold of the lock.

    python -B steps.py <file>        each line: <script.py> <arguments ...>; `#` starts a comment; stops at the first failure"""
import pathlib
import subprocess
import sys
import time

here = pathlib.Path(__file__).parent
for s in open(sys.argv[1], encoding='utf-8'):
    j = s.split('#', 1)[0].split()
    if j:
        print('\n$ %s   (%s)' % (' '.join(j), time.strftime('%H:%M:%S')), flush=True)
        r = subprocess.run([sys.executable, '-B', str(here / j[0]), *j[1:]])
        if r.returncode:
            sys.exit(r.returncode)
