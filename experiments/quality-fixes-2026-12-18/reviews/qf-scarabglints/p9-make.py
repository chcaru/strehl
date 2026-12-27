"""The cure's own master through A2 with the author's answers: the control for the finished trial. A name that has moved by 2 px or less takes his answer; the one more goes by what the lane before said."""
from rv import *
ans = json.loads((HIS.parent / 'finished-TRIAL-3/answers.json').read_text('utf-8')); (R / 'final').mkdir(exist_ok=True); out = R / 'final/same.tif'
S = bench.stack(str(MASTER['cure'])); RM = sys.modules['bench.remake']; at = lambda s: tuple(map(int, s.split()[1].split(',')))
try: bench.remake('green-scarab-a2', on=S, out=str(out))
except RM.Asks as why: asks = why.asks
let, take = {}, {}
for k in asks:
    near = [(w, q) for w in ('let', 'take') for q in ans[w] if q.split()[0] == k.split()[0] and max(abs(a - b) for a, b in zip(at(q), at(k))) <= 2]
    if near: {'let': let, 'take': take}[near[0][0]][k] = ans[near[0][0]][near[0][1]]
    else: print('asked of the cure alone:', k, asks[k]); take[k] = 'held to the chosen outline, as before'
print(len(asks), 'asked;', len(let), 'let'); got = bench.remake('green-scarab-a2', on=S, out=str(out), let=let, take=take); print('frame', got.record['frame'])
