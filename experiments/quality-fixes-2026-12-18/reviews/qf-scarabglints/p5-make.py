"""Point 5: both made, with the answers that the lane before gave (qf-curefinals.md, section 3): the crumb let, two places free, the rest held to the chosen outline."""
from rv import *
for k in sys.argv[1:] or ('cure', 'stand'):
    S = bench.stack(str(R / 'stand/master.tiff' if k == 'stand' else MASTER['cure'])); asks = json.loads((R / f'out/asks-{k}.json').read_text('utf-8'))
    let = {q: 'as the lane before let it' for q in asks if q.startswith('crumb') or q in ('outline 4472,6888', 'outline 1886,2447', 'outline 1887,2447')}
    (R / 'final').mkdir(exist_ok=True); got = bench.remake('green-scarab-a2', on=S, out=str(R / f'final/{k}.tif'), let=let, take={'outline': 'held to the chosen outline, as before'}); print(k, 'peak', got.peak)
a, b = (json.loads((R / f'out/asks-{k}.json').read_text('utf-8')) for k in ('cure', 'stand')); print('the same questions of both:', a == b, [k for k in a.keys() ^ b.keys()])
