"""Where each subject's masters, map, planes and dump lie; writes G:/strehl-work/qf-glintring/scan/<subject>.json for planescan.py and measure.py.

    python subjects.py [<subject> ...]"""
import json
import pathlib
import sys

G = pathlib.Path('G:/strehl-work/qf-glintring')
I = 'C:/strehl-scratch/impl/'
SC = I + 'qf-sternocera/stage-c/out/'
import run  # noqa: E402

DEFAULT = {'sternA': SC + 'A', 'sternB': SC + 'B', 'jav': I + 'qf-hazerule/runs/u-p1', 'jav2': I + 'qf-hazerule/runs/u-p2', 'dfly': I + 'restack/dragonfly',
           'ggs': I + 'qf-review-flakeline/runs/ggs-off', 'gs': I + 'restack/green-scarab', 'gw': I + 'restack/glitter-weevil', 'n11': I + 'qf-review-hazerule/runs/may-u-n11'}


def seconds(c):
    return (c >> 16) / (c & 0xffff)


def one(name):
    cap, mp = run.SUBJECTS[name]
    o = G / 'out'
    arms = {'default': DEFAULT[name] + '/master.tiff'}
    ring = pathlib.Path(I + 'qf-review-sternocera/out/Aring') if name == 'sternA' else o / ('ring-' + name)
    off = pathlib.Path(SC + 'Anolayer') if name == 'sternA' else o / ('off-' + name)
    arms['ring'] = str(ring / 'master.tiff')
    arms['off'] = str(off / 'master.tiff')
    for a in ('rim', 'both'):
        if (o / ('%s-%s' % (a, name)) / 'run.json').exists():
            arms[a] = str(o / ('%s-%s' % (a, name)) / 'master.tiff')
    if not mp:
        mp = [str(p) for p in ring.glob('*.warpmap.txt')]
        pick = [p for p in mp if 'in-focus map chosen' in open(p, encoding='utf-8').read()] or [p for p in mp if 'strategy S4' not in open(p, encoding='utf-8').read()]
        assert len(pick) == 1, mp
        mp = pick[0]
    depth = [p for p in (ring / 'result.depth.json', pathlib.Path(DEFAULT[name]) / 'result.depth.json') if p.exists()][0]
    d = json.load(open(depth))
    index = {n.replace('.straw', ''): i for i, n in enumerate(d['frames'])}
    base, short = {}, {}
    for s in open(cap + '/events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] != 'capture_buffered':
            continue
        q = e['data']
        f = q['response']['files'][0]['name']
        if (q.get('tier') or 'base') == 'base':
            if f in index:
                base[q['ordinal']] = f
        else:
            short.setdefault(q['ordinal'], {})[seconds(q['exposure']['shutter'])] = f
    real = lambda f: next(p for p in (cap + '/' + f + '.straw', cap + '/' + f) if pathlib.Path(p).exists())      # noqa: E731
    planes = [dict(index=index[base[p]], base=real(base[p]), shorts=[real(f) for _, f in sorted(short.get(p, {}).items(), reverse=True)]) for p in sorted(base)]
    r = dict(name=name, map=mp, cover=d['cover']['k'] if isinstance(d.get('cover'), dict) else 1.0, planes=planes, arms=arms, off=arms['off'],
             dump=I + 'qf-review-sternocera/glint/A' if name == 'sternA' else str(G / 'dump' / name).replace('\\', '/'))
    (G / 'scan').mkdir(exist_ok=True)
    json.dump(r, open(G / 'scan' / (name + '.json'), 'w'), indent=1)
    print(name, 'planes', len(planes), 'of', len(d['frames']), 'with short', sum(bool(p['shorts']) for p in planes), 'cover', r['cover'], {k: pathlib.Path(v).exists() for k, v in arms.items()})


if __name__ == '__main__':
    for n in sys.argv[1:] or DEFAULT:
        one(n)
