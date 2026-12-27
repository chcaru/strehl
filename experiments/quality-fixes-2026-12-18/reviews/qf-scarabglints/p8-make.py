"""Both stand-ins through `remake`: asks, then the same answers by place. The outline and the wide level of each are kept."""
from rv import *
import shutil
RM = sys.modules['bench.remake']; was = RM._write
for k in sys.argv[1:] or 'FN':
    def _write(files, made, record, k=k):
        for q in ('alpha', 'wide-90'): shutil.copyfile(made[0].parents[1] / f'{q}.npy', R / f'out/{q}-{k}.npy')
        was(files, made, record)
    RM._write = _write; S = bench.stack(str(R / f'stand{k}/master.tiff')); out = R / f'final/{k}.tif'
    try: bench.remake('green-scarab-a2', on=S, out=str(out)); continue
    except RM.Asks as why: asks = why.asks
    (R / f'out/asks-{k}.json').write_text(json.dumps(asks), 'utf-8')
    free = lambda q: q.startswith('crumb') or any(max(abs(int(a) - x), abs(int(b) - y)) <= 6 for a, b in [q.split()[1].split(',')] for x, y in ((4472, 6888), (1886, 2447)))
    let = {q: 'as the lane before let it' for q in asks if free(q)}; print(k, len(asks), 'asked, let', list(let)); bench.remake('green-scarab-a2', on=S, out=str(out), let=let, take={'outline': 'held to the chosen outline, as before'})
