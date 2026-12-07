"""Rule-51 timings for the green-pair lift: per stack and fold, arms off, on, on, off; each arm's pass 1
from an empty cache, then pass 2 reusing it. STREHL_FOLD_TRACE=1; wall seconds and the trace lines kept.
Masters are not kept (render.py without --keep).

  python timing-pair.py <name>=<capture>[,KEY=VALUE...] [...] [--folds gpu,cpu]
"""
import pathlib
import re
import shutil
import subprocess
import sys
import time

R = str(pathlib.Path(__file__).with_name('render.py'))
SCRATCH = pathlib.Path('C:/strehl-scratch/impl-2026-12-05')
folds = ['gpu', 'cpu']
specs = []
for a in sys.argv[1:]:
    if a.startswith('--folds='):
        folds = a.split('=', 1)[1].split(',')
    else:
        specs.append(a)
for spec in specs:
    name, _, rest = spec.partition('=')
    capture, *kv = rest.split(',')
    cache = SCRATCH / 'cache' / pathlib.Path(capture).name
    for fold in folds:
        for i, arm in enumerate(['off', 'on', 'on', 'off']):
            env = kv + ['STREHL_GREEN_PAIR_LIFT=' + arm, 'STREHL_FOLD_TRACE=1']
            if fold == 'cpu':
                env.append('STREHL_GPU_FOLD=off')
            shutil.rmtree(cache, ignore_errors=True)
            walls = []
            for p in (1, 2):
                tag = 't-%s-%s-%s%d-p%d' % (name, fold, arm, i, p)
                t = time.time()
                r = subprocess.run([sys.executable, R, tag, capture, *env], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True)
                walls.append(time.time() - t)
                log = (SCRATCH / 'out' / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
                trace = [l for l in log.splitlines()
                         if re.search(r'fold trace|s over .*ms each\)|green pair lift|^pyramid|^timing|^total', l)]
                print('%s %s %s pass %d exit %d wall %.1f s' % (name, fold, arm, p, r.returncode, walls[-1]))
                for l in trace[:24]:
                    print('    ' + l[:220])
                sys.stdout.flush()
            shutil.rmtree(cache, ignore_errors=True)
