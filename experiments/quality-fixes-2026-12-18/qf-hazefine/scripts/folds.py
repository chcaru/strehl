"""Folds of the two kept windows (another lane's, read only) by the engine, on the card and on the processor at once.    a `run` line of lane.py:
    python -B folds.py <mine|main|merged> <window> ...
mine: this lane's program, all arms. main: the program of main, the three arms it has. merged: main merged in, all arms. The windows were filled by another build, so
every fold is for a look only (`--filled-by`). Output: folds/<program>-<window>-<arm>/, and one line each: exit, the engine's own
count of values that differ between card and processor, SHA-256 of both lights."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

G = pathlib.Path('G:/strehl-work/qf-hazefine')
P = dict(mine='C:/strehl-scratch/impl/qf-hazefine/bin/strehl.exe', main='C:/strehl-scratch/impl/qf-hazefine/bin/strehl-main.exe',
         merged='C:/strehl-scratch/impl/qf-hazefine/bin/strehl-merged.exe')
K = pathlib.Path('G:/strehl-work/tb3-window/store2')
# Their owner has tidied that folder away. Another lane's copy of the same two windows: same keys, same hashes of every block.
COPY = pathlib.Path('G:/strehl-work/tb5-review-sockets/store')
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'LOCALAPPDATA': str(G / 'settings'), 'STREHL_CACHE_DIR': str(G / 'cache')}
RULE, FIRST = 'STREHL_PYRAMID_COARSE_EVIDENCE=', 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST='
ARMS = dict(off=(), relative=(RULE + 'relative',), old=(RULE + 'relative-contrast',))
MORE = dict(old2=(RULE + 'relative-contrast', FIRST + '2'), new=(RULE + 'relative-contrast', FIRST + '1'), plain1=(RULE + 'relative', FIRST + '1'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


who = sys.argv[1]
print(who, sha(pathlib.Path(P[who])))
for w in sys.argv[2:]:
    at = (K if (K / w).exists() else COPY) / w
    build = json.load(open(at / 'window.json'))['build']
    for arm, sets in (ARMS | (MORE if who != 'main' else {})).items():
        d = G / 'folds' / ('%s-%s-%s' % (who, w, arm))
        shutil.rmtree(d, ignore_errors=True)
        x = subprocess.run([P[who], 'window', str(at), '--on', 'both', '--out', str(d), '--filled-by', build, *[q for s in sets for q in ('--set', s)]],
                           env=ENV, capture_output=True, text=True, encoding='utf-8', errors='replace')
        a = json.load(open(d / 'fold.json')) if (d / 'fold.json').exists() else {}
        says = [s for s in (x.stdout + x.stderr).splitlines() if 'coarse evidence' in s or 'differ' in s]
        print(who, w, arm, 'exit', x.returncode, 'differ', a.get('differ'), 'card', sha(d / 'light-card.f32'), 'processor', sha(d / 'light-processor.f32'), says or (x.stdout + x.stderr)[-900:], flush=True)
