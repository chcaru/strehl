"""The programs of the engine port said in the calculus, on the real planes.     python probe-port.py"""
from common import *
import folds
from folds import port, FLOOR
smooth = lambda v, a, b: (lambda t: t * t * (3.0 - 2.0 * t))(clip((v - a) / (b - a), 0.0, 1.0))
s = Session(EXE)
folds.open_planes(s, 'p', 0, [1020, 780, 1532, 1292])
run = lambda **k: s.run(lambda w: port(w, **k), planes='p')
plain = run()
print('identity against no program at all: values that differ', int((plain != run(light=lambda h, f: f * 1.0, vote=lambda h, v, k: v * 1.0, share=lambda h: 1.0)).sum()), 'of', plain.size, 'word', s.last['word'])
texts = {
  'lantern (deep planes lit six times)': dict(light=lambda h, f: f * mix(1.0, 6.0, 1.0 - smooth(h.z, 90.0, 104.0))),
  'hairs (only planes in front of 104 vote)': dict(vote=lambda h, v, k: v * smooth(h.z, 100.0, 108.0)),
  'stops (light by its logarithm, and back)': dict(light=lambda h, f: log2(high(f, 0.0) + FLOOR), back=lambda v: exp2(v) - FLOOR)}
out = {}
for k, t in texts.items():
    v = out[k] = run(**t)
    print(f'{k}: {(np.abs(v - plain) > 0.02 * np.abs(plain) + 1).mean():.1%} of values moved, mean {plain.mean():.0f} -> {v.mean():.0f}, {s.last["steps"]} steps, word {s.last["word"]}')
h = s.run(lambda w: folds.all_sites(w, folds.held), planes='p')
print('stops through the port against `held`: greatest gap', f'{np.abs(np.log2(h + 25) - np.log2(out[list(out)[-1]] + 25)).max():.1e}', 'stops')
s.close()
