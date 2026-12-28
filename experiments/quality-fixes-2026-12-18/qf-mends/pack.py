"""The candidate's folder: the three files of the finish, the list of every mend, the mended light itself, and what all was made of: python -B pack.py"""
from check import *                                                             # noqa: F403
import hashlib
import shutil
import subprocess
import tifffile
from choose import CARRY, CUT, HOLD, REFUSED
TO, NAME = G / 'candidate-2', 'green-scarab-a2-mended-CANDIDATE'
NO_GRID = pathlib.Path('G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid/green-scarab-a2-no-grid-CANDIDATE.tif')


def sha(file):
    h = hashlib.sha256()
    with open(file, 'rb') as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def form(file):
    with tifffile.TiffFile(file) as t:
        p = t.pages[0]
        return {'shape': p.shape, 'dtype': str(p.dtype), 'compression': int(p.compression), 'photometric': int(p.photometric), 'icc': hashlib.sha256(p.tags['InterColorProfile'].value).hexdigest()[:16] if 'InterColorProfile' in p.tags else None,
                'resolution': str(p.tags['XResolution'].value) if 'XResolution' in p.tags else None, 'pages': len(t.pages)}


if __name__ == '__main__':
    TO.mkdir(exist_ok=True)
    for end in ('.tif', '.jpg', '-2400.jpg'):
        shutil.copyfile(G / 'made-candidate' / f'scarab-A2{end}', TO / f'{NAME}{end}')
    tif = TO / f'{NAME}.tif'
    a, b = form(tif), form(FINAL)
    print('form', a, '; the same as the newer final:', a == b)
    whole, new = tifffile.imread(tif), file('candidate')
    print('px of the file that differ from the picture that was measured:', int((whole[:, X:X + new.shape[1]] != new).any(-1).sum()))
    own = tifffile.imread(FINAL)
    grid = np.abs(np.asarray(tifffile.imread(NO_GRID), np.float32)[:, X:X + new.shape[1]] - own[:, X:X + new.shape[1]]).max(2) > STEP
    del whole, own
    done, first = ({(r['window'], r['x'], r['y']): r for r in json.loads(f.read_text())['mends']} for f in (OUT / 'check-nearer-whole.json', G / 'round-1/check-nearer.json'))
    mends, light = [], {}
    for name in WINDOWS:
        w = opened(name)
        v, m, who, rows = state(name)
        i, j = np.nonzero(m)
        light[f'{name}_row'], light[f'{name}_column'] = (i + w.where(0, 0)[1]).astype(np.uint16), (j + w.where(0, 0)[0]).astype(np.uint16)
        light[f'{name}_mask'], light[f'{name}_light'] = m[i, j], v[i, j]
        g = grid[on(w)]
        for r in rows:
            q = done[name, r['x'], r['y']]
            mends.append({'x in the file': int(r['x']) + X, 'y in the file': int(r['y']) + Y, 'x in the merge': int(r['x']), 'y in the merge': int(r['y']), 'px to each side': r['r'], 'what': r['kind'],
                          'merged from planes': r['planes'], 'the sharp shot it was held against': r['shot'], 'distance from that shot through the whole finish, 1 = the newer final': q['q finished'],
                          'the same in the first round, from the bare shot': first[name, r['x'], r['y']]['q finished'], 'carried on in the second round at': [list(k) for k, v in CUT.get(name, {}).items() if v == (r['x'], r['y'])],
                          'px that the no-grid candidate changes too': int((g & (who == r['n'])).sum())})
    np.savez_compressed(TO / 'mends.npz', **light)
    told = json.loads((G / 'store' / 'through').joinpath(next(p.name for p in (G / 'store' / 'through').iterdir() if (p / 'told.json').is_file()), 'told.json').read_text())
    tree = subprocess.run(['git', '-C', str(HERE), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    record = {'what': 'the newer final of the green scarab with torn glints mended inside three kept windows; the finish green-scarab-a2, only its last row run again',
              'marks': ['for this photograph only', 'not timed', 'not cleared'],
              'files': {p.name: sha(p) for p in sorted(TO.iterdir()) if p.name.startswith(NAME) and p.suffix in ('.tif', '.jpg')},
              'made of': {'the newer final': sha(FINAL), 'its merge, the mix': sha(MIX / 'master.tiff'), 'the mask of the mix': sha(MIX / 'mask.npy'), 'the answers to the finish': sha(WORDS),
                          'the program strehl': sha(os.environ['BENCH_PROGRAM'])},
              'scripts': f'experiments/quality-fixes-2026-12-18/qf-mends at {tree}', 'switches of the mends': ONE, 'switches of the layer over the glints': AFTER,
              'mends.npz': 'for each window the row and column in the upright merge, the mask, and the mended light in sensor steps above black, before the layer over the glints',
              'held back by hand, x, y, px, the light of the newer final is kept there': HOLD, 'carried on by hand, corners in px from the place': {f'{x},{y}': v for (x, y), v in CARRY.items()}, 'refused': {n: {f'{x},{y}': why for (x, y), why in q.items()} for n, q in REFUSED.items()},
              'px that kept the light of the finish': told.get('px of its own'), 'mends': mends}
    (TO / f'{NAME}.tif.made.json').write_text(json.dumps(record, indent=1), 'utf-8')
    print(len(mends), 'mends;', sum(q['px that the no-grid candidate changes too'] > 0 for q in mends), 'touch what the no-grid candidate changed:',
          [(q['x in the merge'], q['y in the merge'], q['px that the no-grid candidate changes too']) for q in mends if q['px that the no-grid candidate changes too']])
    for p in sorted(TO.iterdir()):
        print(p, p.stat().st_size)
