"""The folds of parts 2 and 3: the kept window under other switches, one at a time, with its turn in the queue. For this photograph only, not timed, not cleared.

    python -B arms.py fold 3      a merge by its name below, with the second read's mask where it has one -> p3/arm-<name>.npz, fold-<name>.json
    python -B arms.py finish 3    that merge through the finish with nothing held -> p3/free-<name>.npy

It uses a copy of `places.py`, `tiles.py` and `deck.py` of qf-strayplanes (bee534e56), whose folders and lane name alone are changed. The copy lies in this lane's scratch."""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import hashlib
import json
import pathlib
import time

import numpy as np

sys.path.insert(0, 'G:/strehl-work/qf-k1/tools')
import places as P                                                              # noqa: E402

OUT = F.MINE / 'p3'
TWO = F.HAZE | {'STREHL_PYRAMID_PITS': 'two-reads'}
FROM_1 = {'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'}
ARMS = {'M': TWO, '3': TWO | FROM_1, '4': F.HAZE | FROM_1}
SETTINGS = {'b': {'STREHL_PYRAMID_POOLED_RATIO': '1'}, 'c': {'STREHL_PYRAMID_POOLED_RATIO': '4'}, 'd': {'STREHL_ENSEMBLE_N_REF': 'off'}, 'e': {'STREHL_GATE_FLOOR': 'white'}}
ARMS |= {f'{n}-from-{k}': TWO | (FROM_1 if k == '1' else {}) | s for n, s in SETTINGS.items() for k in '12'}


def fold(name):
    import bench
    f = OUT / f'arm-{name}.npz'
    assert not f.exists(), 'that arm stands'
    w, own, kept = P.opened(), bench._folded, {}

    def keep(w, d, on, said):
        """The bench reads the light and throws the rest of the engine's folder away: the mask is taken before."""
        kept['about'] = json.loads((d / 'fold.json').read_text())
        mask = d / 'pits-processor.f32'
        if mask.is_file():
            wide, high = kept['about']['size']
            corner = [2 * p - q for p, q in zip(kept['about']['at'], w._rect)]
            kept['mask'] = np.array(w._stand(bench._spread(np.fromfile(mask, '<f4').reshape(high, wide)), corner))
        return own(w, d, on, said)

    bench._folded = keep
    with P.held(f'fold {name}'):
        F.no_flag()
        t = time.time()
        a = bench.fold(w, ARMS[name], on='processor', **P.as_of(w))
        t = time.time() - t
    np.savez(f, light=np.asarray(a.light, np.float32), **({'mask': kept['mask']} if 'mask' in kept else {}))
    about = kept['about']
    told = {'fold': name, 'switches given': ARMS[name], 'recipe as resolved': about.get('recipe'), 'seconds': round(t, 1), 'program': hashlib.sha256(pathlib.Path(F.PROGRAM).read_bytes()).hexdigest(),
            'processor': about.get('processor'), 'same_build': about.get('same_build'), 'said': str(a)}
    (OUT / f'fold-{name}.json').write_text(json.dumps(told, indent=1), 'utf-8')
    print(json.dumps(told, indent=1))
    if name == 'M':
        with np.load(F.FOLDS / 'arm-2.npz') as z:
            print('against the kept arm 2: values that differ', int((z['light'] != a.light).sum()), 'of', a.light.size)


def finish(*names):
    from bench import finish as carry, stack, through
    w, S = P.opened(), stack(P.MASTER)
    t = through(P.FINISH, on=S)
    for name in names:
        f = OUT / f'free-{name}.npy'
        if f.exists():
            continue
        with np.load(OUT / f'arm-{name}.npz') as z:
            light = z['light']
        with P.held(f'finish {name}'):
            F.no_flag()
            v = carry(w, P.AFTER, light=light, **P.as_of(w))
        v = t.lay((w, v), freed=True).codes
        np.save(f, np.asarray(v[F.AT[1]:F.AT[1] + F.SIDE, F.AT[0]:F.AT[0] + F.SIDE]))
        del v
        print('finished', name, flush=True)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'fold': fold, 'finish': finish}[sys.argv[1]](*sys.argv[2:])
