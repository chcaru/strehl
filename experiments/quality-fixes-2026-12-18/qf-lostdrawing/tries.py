"""Question 6: TRIES IN THE NUMPY COPY, no engine result. Each is written beside the engine's folds so that arms.py judges all alike.
    python -B tries.py <subject> range                 the darkest and the brightest plane at each px (needed by 'lift')
    python -B tries.py <subject> lift                  a smooth lift, on the engine's own sum before the clamp, today's and with the haze switch
    python -B tries.py <subject> copy <arm> ...        the merge of bench/replay.py over the whole window: 'today' and 'haze' only check it
                                                       against the engine; 'bound' and 'haze, bound' have one line changed

lift: where the sum of the sizes lies under the darkest plane over a whole neighbourhood, its light is wrong but its drawing is right. Today each
px is then set to the darkest plane on its own. Here the sum is raised as a whole, by a smooth amount (the greatest need within R px, smoothed),
and only then clamped, as today. Where under half of the px near by need it, nothing changes; from 0.8 on all of it.
bound: the join lane's round 4 idea in all light, not in filled light alone: a size adds to a plane's evidence at most twice what its finer sizes
already give."""
import inspect
import textwrap
import cv2
import places as P
from common import *
from folds import folder, slug

OFF = 256


def lift(total, low, high, r=8, begin=.5, full=.8):
    out = np.empty_like(total)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    for c in range(3):
        t, lo, hi = (np.ascontiguousarray(a[..., c]) for a in (total, low, high))
        need = np.maximum(lo - t, 0)
        share = np.clip((P.gb((need > 0).astype('f4'), r) - begin) / (full - begin), 0, 1)
        out[..., c] = np.clip(t + share * P.gb(cv2.dilate(need, k), r), lo, hi)
    return out


def bounded(times):
    """The merge of the bench with one line of its first pass changed."""
    text = textwrap.dedent(inspect.getsource(R.Merge._first))
    old = 'evidence = z if k == 0 else 2 * reduce(evidence) + z'
    assert text.count(old) == 1
    text = text.replace(old, 'pooled = None if k == 0 else 2 * reduce(evidence); evidence = z if k == 0 else pooled + np.minimum(z, F(%g) * pooled)' % (times / 2))
    space = dict(vars(R))
    exec(text, space)
    return type('Bounded', (R.Merge,), {'_first': space['_first']})


if __name__ == '__main__':
    name, what, *more = sys.argv[1:]
    f = folder(name)
    load = lambda s: np.load(f / (slug(s) + '.npy'))
    if what == 'range':
        w = opened(name).wide
        lo = hi = None
        for k in range(len(w.frames)):
            d = w._read(k)[:-1]
            lo, hi = (d.copy(), d.copy()) if lo is None else (np.minimum(lo, d, out=lo), np.maximum(hi, d, out=hi))
        for s, a in (('low', lo), ('high', hi)):
            np.save(f / (s + '.npy'), np.ascontiguousarray(w._stand(bench._picture(w, a))[OFF:-OFF, OFF:-OFF]))
        print(name, 'range done', flush=True)
    elif what == 'lift':
        low, high = load('low'), load('high')
        for s, plain, to in (('no clamp', 'today', 'lift'), ('haze, no clamp', 'haze', 'haze, lift')):
            t, ref = load(s), load(plain)
            print(name, s, 'clamped by hand against the engine: most %.3f DN' % np.abs(np.clip(t, low, high) - ref).max())
            a = lift(t, low, high)
            print('   moved %.1f %% of the values by over 1 DN' % (100 * (np.abs(a - ref) > 1).mean()), flush=True)
            np.save(f / (slug(to) + '.npy'), a)
    elif what == 'copy':
        R.THREADS = 1 if name == 'dragonfly' else 2
        w = opened(name).wide
        for s in more:
            m = (bounded(2) if 'bound' in s else R.Merge)(w, HAZE if 'haze' in s else {})
            a = m.shown(w, np.clip(m.total(m.levels), m.low, m.high))[OFF:-OFF, OFF:-OFF]
            if s in ('today', 'haze'):
                d = np.abs(a - load(s))[256:-256, 256:-256]
                print(name, s, 'the copy against the engine: 99 %% within %.4f DN, most %.3f' % (np.percentile(d, 99), d.max()), flush=True)
            else:
                np.save(f / (slug(s) + '.npy'), a)
                print(name, s, 'done', flush=True)
            del m
