"""Lines 3, 4 and 14 of lines.md: the made stacks, as files and as arrays, and against the bench of another commit.

    python answers.py take SCRIPTS OUT NAME     the answers on one made stack's own windows, by the bench in the folder SCRIPTS (that of main, or this one)
    python answers.py judge MAINS OURS PART     '14': what the two takings differ in; or the NAME of a made stack: lines 3 and 4 on it, by this bench, against MAINS;
                                                or 'upside': the input of line 4 that must fail

NAME is stack, single, crossed or unrestored: one in each run, for a run with all four held more than 2.5 GB.

BENCH_STORE and BENCH_PROGRAM set. Each taking wants a store of its own that is empty."""
import hashlib
import json
import pathlib
import pickle
import shutil
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
SIZE = 512
STACKS = {'stack': ('stack', None), 'single': ('single', {'STREHL_PIXEL_SHIFT': 'off'}), 'crossed': ('crossed', None),
          'unrestored': ('stack', {'STREHL_OPTICAL_RESTORE': 'off'})}           # without the restoration the engine folds in pieces


def sha(file):
    return hashlib.sha256(pathlib.Path(file).read_bytes()).hexdigest()


def places(m):
    """Five places of the picture as its shots lie, 1250 x 1000: the pit, the glint and the hair of the beetle, even ground, and the picture's edge. The upright one is turned by a quarter."""
    return [(1249 - y, x) for x, y in (m.places[n] for n in ('pit', 'glint', 'hair', 'ground'))] + [(64, 500)]


def asked(b, w, at):
    """The answers of the questions at one place of a window: numbers and arrays, nothing that names the stack."""
    x, y = at
    out = {}
    v = b.window(w.folder, at=(x, y), size=128, turn=0)
    L = b.lost(v, (x, y), size=96, shots=False)
    out['lost'] = [L.answer, L.sharpest, L.most, list(L.sharp), dict(L.detail), dict(L.beside), L.kept, L.agree, L.control, list(L.holes), {k: np.asarray(a) for k, a in L.arrays.items()}]
    W = b.why(v, x, y)
    out['why'] = [W.sharpest, W.beside, W.one_way, W.took, W.writer, W.moved, W.clamped_to, W.light, W.values, W.detail]
    A = b.along(v.planes, ((x - 40, y), (x + 40, y)))
    out['along'] = [A.light, A.sharp, A.numbers]
    T = b.by_size(v)
    out['by_size'] = [T.light, T.took, T.together, T.total]
    R = b.replay(v)
    out['replay'] = [R.light, R.total, R.low, R.high, R.off]
    return out


def folded(b, m, w):
    """The merges of line 4 at the pit and the glint."""
    out = []
    for x, y in places(m)[:2]:
        v = b.window(w.folder, at=(x, y), size=128, turn=0)
        for k in dict(planes=range(3, 9)), dict(planes=[2, 9, 10]), dict(inside=(x, y, 40)), dict(without='clamp'), dict(without='gate'):
            try:
                out.append(b.fold(v, **k).light)
            except (ValueError, RuntimeError) as why:                               # an answer too
                out.append(f'{next(iter(k))}: {why}')
    return out


def same(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(same(p, q) for p, q in zip(a, b))
    if a is None or b is None or isinstance(a, str):
        return a == b
    return np.array_equal(np.asarray(a), np.asarray(b), equal_nan=np.asarray(a).dtype.kind == 'f')


def whole(b, m, name):
    """One of the made stacks opened whole, as its shots lie."""
    folder, switches = STACKS[name]
    w = b.window(getattr(m, folder), at=m.places['pit'], size=200, store=m.store, switches=switches)
    return b.window(w.folder, turn=0).wide


def take(scripts, out, name):
    sys.path.insert(0, str(scripts))
    import bench as b
    m, out = b.made_stack(), pathlib.Path(out)
    out.mkdir(exist_ok=True)
    with open(out / f'{name}.pickle', 'xb') as file:            # never over another taking
        w = whole(b, m, name)
        its = {'folder': w.folder.name, 'note': pathlib.Path(w._note).name if w._note else None,
                           'files': {p.name: sha(p) for p in sorted(w.folder.iterdir()) if p.is_file() and p.name in ('window.json', 'planes.bin', 'whole.f32')},
                           'head': json.loads((w.folder / 'window.json').read_text())}
        its['card'], its['processor'] = b.fold(w).light, b.fold(w, on='processor').light
        if name in ('stack', 'crossed'):
            its['finish'] = b.finish(w).light
            its['asked'] = [asked(b, w, p) for p in places(m)]
            its['folds'] = folded(b, m, w)
        print(name, w.folder.name, w.shape, f'{len(w.frames)} planes, {w.about["per_chunk"]} in a piece, whole: {w.is_whole}', flush=True)
        pickle.dump(its, file)


def head(a, b):
    """The fields that differ between two heads, by name."""
    return sorted(k for k in {*a, *b} if a.get(k, 'none') != b.get(k, 'none'))


def judge(mains, ours, part):
    mains, ours = ({n: pickle.loads((pathlib.Path(p) / f'{n}.pickle').read_bytes()) for n in (STACKS if part == '14' else ['stack'])} for p in (mains, ours))
    ok = lambda v: 'passed' if v else 'NOT MET'
    if part == '14':
        print('LINE 14. This bench against the other, on the stacks as shots')
    for name in STACKS if part == '14' else ():
        a, b = mains[name], ours[name]
        print(f'  {name}: ' + ', '.join(f'{k} {"the same" if same(a[k], b[k]) else "NOT THE SAME"}' for k in a) + (f'; the heads differ in {head(a["head"], b["head"])}' if a['head'] != b['head'] else ''))
    if part == '14':
        return
    sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
    import bench as b
    m, mine = b.made_stack(), []

    def through(w, planes=None, **k):
        a = w.about
        v = b.stack_from(planes or w.planes, **{'white': a['white'] - a['black'], 'variance': [q[::2, ::2] for q in w.variance], 'share': w.noise, 'gate': a['thresholds'], 'pieces': a['per_chunk'],
                                                'mosaic': len(a['sites']) == 4, 'what': 'a window of the made stack'} | k)
        mine.append(v.folder)
        return v
    try:
        if part == 'upside':                                                         # a run of its own, for its memory
            w = whole(b, m, 'stack')
            v = through(w, planes=list(w.planes)[::-1], variance=[q[::2, ::2] for q in w.variance][::-1], share=np.asarray(w.noise)[::-1])
            n = 0
            for p, theirs in zip(places(m), mains['stack']['asked']):
                got = asked(b, v, p)
                n += sum(same(got[q], theirs[q]) for q in got)
            print(f'LINE 4, must fail, the planes upside down in order: {n} of 25 the same: {ok(n < 25)}')
        for name, line in ('stack', '3 a'), ('single', '3 b'), ('crossed', '3 a, the third stack'), ('unrestored', '3 a, folded in pieces'):
            if name != part:
                continue
            w = whole(b, m, name)
            before = {p.name: sha(p) for p in w.folder.iterdir() if p.is_file()}
            v = through(w)
            files = {n: sha(w.folder / n) == sha(v.folder / n) for n in ('planes.bin', 'whole.f32')}
            old, new = (np.fromfile(q.folder / 'whole.f32', '<f4') for q in (w, v))
            print(f'LINE {line}. {name}: {int((old != new).sum())} of {old.size} values of whole differ, files the same: {files} {ok(all(files.values()))}\n'
                  f'    the heads differ in: {", ".join(head(w.about, v.about))}; the window handed out is as it was: {before == {p.name: sha(p) for p in w.folder.iterdir() if p.is_file()}}')
            if name == 'stack':
                kept, given = w, v
        if part == 'unrestored':
            n = int((np.fromfile(through(w, pieces=None).folder / 'whole.f32', '<f4') != old).sum())
            print(f'    must fail, the same planes said to be one piece: {n} values differ {"" if n else "NOT JUDGED for it: it changes no byte here"}')
        if part != 'stack':
            return
        print('  What must fail, on the four-shot stack: how many values of the merge differ')
        w = kept
        old = np.fromfile(w.folder / 'whole.f32', '<f4')
        other = [np.array(p) for p in w.planes]
        other[5][400, 500] += 200
        for what, k in {'one value moved by 200 steps': dict(planes=other), 'the share left out': dict(share=None), 'the thresholds left out': dict(gate=None),
                        'the noise twice as large': dict(variance=[4 * q[::2, ::2] for q in w.variance]), 'other pieces': dict(pieces=5)}.items():
            n = int((np.fromfile(through(w, **k).folder / 'whole.f32', '<f4') != old).sum())
            print(f'    {what}: {n} {"" if n else "NOT JUDGED for it: it changes no byte here"}')
        x, y = places(m)[0]
        piece = b.window(w.folder, at=(x, y), size=SIZE, turn=0)
        n = b.arrays.levels(SIZE // 2, SIZE // 2)                                  # a smaller picture has fewer sizes of detail
        fewer = dict(share=np.asarray(piece.noise)[:, :n], gate=piece.about['thresholds'][:n])
        v = through(piece, **fewer)
        print(f'LINE 3 c. A piece of {SIZE} px: against the camera\'s window opened there, away from the cut edges by 128 px: '
              f'{int((v.whole[128:-128, 128:-128] != piece.whole[128:-128, 128:-128]).sum())} values differ, the most {abs(v.whole - piece.whole)[128:-128, 128:-128].max():.3f} steps')
        its = through(piece, **fewer)
        own = b.fold(b.window(its.folder, turn=0)).light
        print(f'    against a fold of that piece\'s own planes: {int((own != v.whole).sum())} differ {ok(np.array_equal(own, v.whole))}')
        good = {q: 0 for q in ('lost', 'why', 'along', 'by_size', 'replay')}
        for p, theirs in zip(places(m), mains['stack']['asked']):
            got = asked(b, given, p)
            for q in good:
                same_ = same(got[q], theirs[q])
                good[q] += same_
                if not same_:
                    print(f'    {q} at {p}: parts that differ: {[k for k, (s, t) in enumerate(zip(got[q], theirs[q])) if not same(s, t)]}')
        n = sum(good.values())
        print(f'LINE 4. The same answers as the other bench gives on the stack of files: {good}, {n} of 25 {ok(n == 25)}')
        folds = folded(b, m, given)
        print(f'    fold with planes=, a list, inside= and without=, at two places: {sum(same(s, t) for s, t in zip(folds, mains["stack"]["folds"]))} of {len(folds)} the same, and of the others: {[t for t in folds if isinstance(t, str)]}')
    finally:
        for f in set(mine):
            shutil.rmtree(f, ignore_errors=True)


if __name__ == '__main__':
    {'take': take, 'judge': judge}[sys.argv[1]](*sys.argv[2:5])
