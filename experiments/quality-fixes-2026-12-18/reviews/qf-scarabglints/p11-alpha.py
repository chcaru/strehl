"""The outline and the wide level that the finish made on the cure and on the trial: do they explain the px that part outside the mask? Both runs are asked once and not finished."""
from rv import *
import shutil
RM = sys.modules['bench.remake']; keep = {}
work = R / 'store'
for k, f in (('same', MASTER['cure']), ('new', HIS.parent / 'mixed-TRIAL-3/master.tiff')):
    if (R / f'out/alpha-{k}.npy').exists(): continue
    S = bench.stack(str(f)); got = {}
    was = RM._write
    def _write(files, made, record, k=k):
        for q in ('alpha', 'wide-90', 'alpha-rim', 'skirt'):
            p = made[0].parents[1] / f'{q}.npy'
            if p.exists(): shutil.copyfile(p, R / f'out/{q}-{k}.npy')
        raise SystemExit('kept')
    try: bench.remake('green-scarab-a2', on=S, out=str(R / f'final/x-{k}.tif'))
    except RM.Asks as why: asks = why.asks
    ans = json.loads((HIS.parent / 'finished-TRIAL-3/answers.json').read_text('utf-8')); at = lambda s: tuple(map(int, s.split()[1].split(','))); let, take = {}, {}
    for q in asks:
        near = [(w, p) for w in ('let', 'take') for p in ans[w] if p.split()[0] == q.split()[0] and max(abs(a - b) for a, b in zip(at(p), at(q))) <= 2]; {'let': let, 'take': take}[near[0][0] if near else 'take'][q] = 'as before'
    RM._write = _write
    try: bench.remake('green-scarab-a2', on=S, out=str(R / f'final/x-{k}.tif'), let=let, take=take)
    except SystemExit as e: print(k, e, len(asks), 'asked', flush=True)
    RM._write = was
