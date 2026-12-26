"""Every arm of a subject, folded and finished on the processor (STREHL_PYRAMID_PITS=two-reads has no card form), and round 2 on the card as well.
    python -B arms.py <scarab|dragonfly> [arm ...]        "same" as the arm: today against the window lane's own arrays, to the bit"""
from fin import *

name, *which = sys.argv[1:]
which = which or list(ARMS[name])
from contextlib import nullcontext
with render.held('arms-' + name, 14) if which != ['same'] else nullcontext():
    for a in which:
        if a == 'same' or ARMS[name][a][1] is None:
            continue
        whose, sets = ARMS[name][a]
        v, told = finish(name, whose[name], sets)
        np.save(OUT / name / (slug(a) + '.npy'), v)
        (OUT / name / (slug(a) + '.json')).write_text(json.dumps(told | {'switches': sets, 'window': whose[name].name, 'join': head(name, whose)['switches'].get('STREHL_HIGHLIGHT_EDGE', 'unset')}, indent=1))
        line = '%s | %s | %s' % (a, sets, v.shape)
        if a.startswith(('round 2', 'rule alone')):
            c, _ = finish(name, whose[name], sets, on='card', tag='card')
            line += ' | card against processor: %d of %d values differ, most %.3g DN' % ((c != v).sum(), v.size, 65535 * np.abs(c - v).max())
        print(line, flush=True)
if 'same' in which:
    for a, theirs in {'today': 'today', 'best': 'pit-cure-ring-8', 'today, layer off': 'layer-off'}.items():
        f = B / 'fin/first' / name / (theirs + '.npy')
        if f.exists() and (OUT / name / (slug(a) + '.npy')).exists():
            u, t = np.rot90(arm(name, a)), np.load(f)
            print(a, 'against the window lane\'s array: %d of %d values differ' % ((u != t).sum(), t.size), u.shape == t.shape)
