"""Candidate 21: run the identity batch's renders that have no hashed master yet (run21.py, normal mode), again after
an owner's return cuts one off, at most six rounds. Each round waits in run21.py for the queue, the lock, the owner
away and 27 GB.

    python -I ident-loop.py b-ident.txt
"""
import pathlib
import re
import subprocess
import sys

SC = pathlib.Path(__file__).resolve().parent
LEDGER = SC.parent / 'ledger.txt'
batch = SC / sys.argv[1]
lines = [x for x in batch.read_text(encoding='utf-8').splitlines() if x.strip() and not x.startswith('#')]
for rnd in range(6):
    done = set()
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding='utf-8').splitlines():
            m = re.search(r'^\S+ \S+ (\S+) stack exit 0 master [0-9a-f]{64}', line)
            if m:
                done.add(m.group(1))
    todo = [x for x in lines if x.split()[1] not in done]
    if not todo:
        print('all hashed', flush=True)
        sys.exit(0)
    part = SC / ('%s.todo' % batch.stem)
    part.write_text('\n'.join(todo) + '\n', encoding='utf-8')
    print('round %d: %s' % (rnd, ' '.join(x.split()[1] for x in todo)), flush=True)
    subprocess.run([sys.executable, '-I', str(SC / 'run21.py'), str(part)])
sys.exit(1)
