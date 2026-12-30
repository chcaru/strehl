"""Does a camera's stack stay what it was? One taking for each bench, on the same made shots, each into a store of its own; then the two are compared.

    python camera.py take SCRIPTS SHOTS STORE OUT      SHOTS: the folder of made_stack, one for both takings
    python camera.py compare OUT-OF-MAIN OUT-OF-THE-HEAD
    python camera.py cross SCRIPTS STORE-OF-THE-OTHER STORE   opens what the other bench filled, and says whether the engine started

BENCH_PROGRAM set."""
import hashlib
import json
import pathlib
import sys

SETS = {'stack': ('stack', None), 'single': ('single', {'STREHL_PIXEL_SHIFT': 'off'}), 'crossed': ('crossed', None)}


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else pathlib.Path(b).read_bytes()).hexdigest()[:16]


def answer(f):
    try:
        return repr(f())
    except ValueError as e:                                             # a refusal is an answer too
        return f'refused: {e}'


def take(scripts, shots, store, out):
    sys.path.insert(0, scripts)
    import bench as b
    m, got = b.made_stack(shots), {}
    pathlib.Path(store).mkdir(exist_ok=True)
    for name, (which, switches) in SETS.items():
        w = b.window(getattr(m, which), at=m.places['pit'], size=200, store=store, switches=switches)
        its = {f'{name}: the folder': w.folder.name, f'{name}: its note': pathlib.Path(w._note).name}
        its |= {f'{name}: {p.name}': sha(p) for p in sorted(w.folder.iterdir()) if p.is_file() and p.name != 'fill.json'}
        fill = json.loads((w.folder / 'fill.json').read_text())
        its[f'{name}: fill.json but for the clock'] = sha(json.dumps({k: v for k, v in fill.items() if k != 'took'}, sort_keys=True).encode())
        its[f'{name}: the print'] = repr(w)
        for on in 'card', 'processor':
            a = b.fold(w, on=on)
            its |= {f'{name}: fold on the {on}': sha(a.light.tobytes()), f'{name}: what that fold says': repr(a) + a._source}
        its[f'{name}: lost at a place'] = answer(lambda: b.lost(w, m.places['pit'], size=96))
        its[f'{name}: lost at the grid'] = answer(lambda: b.lost(w, at='grid'))
        its[f'{name}: why'] = answer(lambda: b.why(w, *m.places['pit']))
        if name != 'single':
            f = b.finish(w)
            its |= {f'{name}: finish': sha(f.light.tobytes()), f'{name}: what the finish says': repr(f) + str(f.marks)}
        got |= its
    S = b.stack('made')
    file = pathlib.Path(out).with_suffix('.tiff')
    P = b.develop(S, {'exposure': .3}, out=file)
    got |= {'develop: the file': sha(file), 'develop: what it says': repr(S) + P.said, 'develop: the record': file.with_name(file.name + '.made.toml').read_text('utf-8') if file.with_name(file.name + '.made.toml').is_file() else 'none'}
    pathlib.Path(out).write_text(json.dumps(got, indent=1), 'utf-8')
    print(len(got), 'answers kept')


def compare(mains, ours):
    a, b = (json.loads(pathlib.Path(p).read_text('utf-8')) for p in (mains, ours))
    other = [k for k in {**a, **b} if a.get(k) != b.get(k)]
    print(f'{len(a)} answers of main, {len(b)} of the head, {len(other)} differ')
    for k in other:
        print(f'  {k}\n    main: {str(a.get(k))[:700]}\n    head: {str(b.get(k))[:700]}')


def cross(scripts, others, store):
    sys.path.insert(0, scripts)
    import bench as b
    pathlib.Path(store).mkdir(exist_ok=True)
    started, run = [], b._run
    b._run = lambda cmd, *a, **k: (started.append(str(cmd[1])), run(cmd, *a, **k))[1]
    for f in sorted(pathlib.Path(others).glob('*/window.json')):
        w = b.window(f.parent, store=store)
        print(f.parent.name[:12], 'marks', getattr(w, 'marks', None), 'turn', w.turn, 'the engine started', started)


if __name__ == '__main__':
    {'take': take, 'compare': compare, 'cross': cross}[sys.argv[1]](*sys.argv[2:])
