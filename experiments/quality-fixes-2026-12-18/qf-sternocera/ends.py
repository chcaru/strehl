"""Where each part of the subject is sharp, from single frames or the first shot of each group. Reads captures only.

    JAV_BASE=<session> python -B ends.py OUT.json FOLDER [FOLDER ...]      (folders are added to OUT if it is there)
    JAV_BASE=<session> python -B ends.py show OUT.json [LOW HIGH]          the tiles by the place they peak

Tiles of 200 x 200 green cells, find-focus.py's measure (fine detail over the noise, 95th percentile in the tile). A tile counts
when its best frame reads over 1.0; frames wholly out of focus read about 0.5. One frame in memory at a time.
"""
import importlib.util
import json
import pathlib
import sys

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402

import paper  # noqa: E402

spec = importlib.util.spec_from_file_location('ff', pathlib.Path(__file__).with_name('find-focus.py'))
ff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ff)


def places(folder):
    """{place: first frame of the longest exposure there}"""
    foci = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())['focus_positions']
    best = {}
    for line in (pathlib.Path(folder) / 'events.jsonl').read_text(encoding='utf-8').splitlines():
        e = json.loads(line) if line.strip() else {}
        if e.get('event') == 'capture_buffered':
            d = e['data']
            c = d['exposure']['shutter']
            t, at = (c >> 16) / (c & 0xffff), foci[d['ordinal']]
            if at not in best or t > best[at][0]:
                best[at] = (t, str(pathlib.Path(folder) / (d['response']['files'][0]['name'] + '.straw')))
    return best


def add(out, folders):
    out = pathlib.Path(out)
    got = json.loads(out.read_text()) if out.exists() else {}
    for f in folders:
        for at, (t, p) in sorted(places(f).items()):
            if str(at) not in got:
                got[str(at)] = {'s': t, 'file': p, 'b': np.round(ff.score(p)[1], 2).tolist()}
                out.write_text(json.dumps(got))
    show(out)


def show(out, low=0, high=65535):
    got = json.loads(pathlib.Path(out).read_text())
    at = sorted(int(k) for k in got if int(low) <= int(k) <= int(high))
    b = np.array([got[str(k)]['b'] for k in at])
    top, where = b.max(0), b.argmax(0)
    for i, k in enumerate(at):
        mine = (where == i) & (top > 1.0)
        rows, cols = np.nonzero(mine)
        print(k, 's %.3g' % got[str(k)]['s'], 'tiles over 1:', int((b[i] > 1).sum()), 'peak here:', int(mine.sum()),
              'best %.1f' % b[i].max(), 'at', [[int(r), int(c)] for r, c in list(zip(rows, cols))[:6]])


if __name__ == '__main__':
    show(*sys.argv[2:]) if sys.argv[1] == 'show' else add(sys.argv[1], sys.argv[2:])
