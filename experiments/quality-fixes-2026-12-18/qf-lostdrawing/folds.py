"""The engine's folds of a kept window and the finished pictures of them, kept in my own folder as arrays.

    python -B folds.py <subject> <what> ...
What: an arm of common.ARMS (merge and finished picture), 'no clamp' (today's sum), 'haze, no clamp', 'winner <arm>' (the processor's
winners, their share and how far planes were chosen). Each lies over the window less 256 px on each cut side."""
import json
from common import *

MEASURED = pathlib.Path('G:/strehl-work/tb3-window/fin/w1')                     # the window lane's numbers, read only
LEVEL = {'scarab': 81.5, 'dragonfly': 114.7, 'beetle': 49.2}                    # the subject's level, from today's render's log (round 3's fin.py)


def numbers(name):
    f = MEASURED / name
    r = json.loads((f / 'it0.record.json').read_text()) | {'restoration': json.loads((f / 'kernels.json').read_text()), 'subject': LEVEL[name]}
    out = G / 'out' / ('numbers-%s.json' % name)
    out.write_text(json.dumps(r))
    return out


def inner(name, off=256):
    w = opened(name)
    x, y, a, b = w._rect
    w._place = [x + off, y + off, a - 2 * off, b - 2 * off]
    return w


def folder(name):
    f = G / 'out' / name
    f.mkdir(parents=True, exist_ok=True)
    return f


slug = lambda s: s.replace(', ', '-').replace(' ', '-')
load = lambda name, what: np.load(folder(name) / (slug(what) + '.npy'), mmap_mode='r')


def make(name, what):
    w, f = inner(name), folder(name)
    if what in ('no clamp', 'haze, no clamp'):
        a = bench.fold(w, HAZE if 'haze' in what else {}, without='clamp', filled_by=w.build)
        np.save(f / (slug(what) + '.npy'), a.light)
    elif what.startswith('winner '):
        a = bench.fold(w, ARMS[what[7:]], on='processor', filled_by=w.build)
        small = lambda v: v[::2, ::2]
        np.savez(f / (slug(what) + '.npz'), winner=np.array([small(v) for v in a.winner], np.int16), sure=np.array([small(v) for v in a.sure], np.float16),
                 chosen=np.array([small(v) if v is not None else np.ones_like(small(a.winner[0]), 'f4') for v in a.chosen], np.float16), light=a.light)
    else:
        a = bench.finish(w, ARMS[what], on='processor' if what in ('pits', 'pits from 1', 'per level') else 'card', measured=numbers(name), camera='ILCE-7CR:100', filled_by=w.build)
        np.save(f / (slug(what) + '.npy'), a.merge)
        np.save(f / (slug('finished ' + what) + '.npy'), a.light)
    print(name, what, 'done', flush=True)


if __name__ == '__main__':
    name, *whats = sys.argv[1:]
    with held('folds of ' + name):
        for what in whats:
            try:
                make(name, what)
            except Exception as why:
                print(name, what, 'FAILED', str(why)[-900:], flush=True)
