"""The third candidate: the second with one more disc of the newer final, laid into the finished picture so that no px outside it moves: python -B disc.py

choose.LAST names the disc. The finish is not run again, for its look reads up to 48 px round a px that changes. The three files are written by the finish's own `save`,
which must first give the second candidate's three files again byte for byte. Kept: out/finished-candidate-3.npy, and the folder candidate-3 but for its READ-ME and its sheet."""
import ast
from pack import *                                                              # noqa: F403
from PIL import Image
from choose import LAST, OWN
WAS, TO = G / 'candidate-2', G / 'candidate-3'


def files(im, icc, folder):
    """What finishes/green-scarab-a2/make.py writes, by its own function, which cannot be imported without the finish's working folder."""
    tree = ast.parse((HERE.parents[2] / 'finishes/green-scarab-a2/make.py').read_text('utf-8'))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'save']
    (folder / 'out').mkdir(parents=True, exist_ok=True)
    space = {'np': np, 'cv2': cv2, 'tifffile': tifffile, 'Image': Image, 'ICC': icc, 'D': f'{folder.as_posix()}/'}
    exec(compile(tree, 'make.py', 'exec'), space)
    space['save']('A2', im)
    return {end: folder / 'out' / f'scarab-A2{end}' for end in ('.tif', '.jpg', '-2400.jpg')}


if __name__ == '__main__':
    with tifffile.TiffFile(WAS / f'{NAME}.tif') as t:
        icc = t.pages[0].tags['InterColorProfile'].value
        old = t.asarray()
    again = files(old, icc, G / 'tmp/again')
    same = {end: sha(f) == sha(WAS / f'{NAME}{end}') for end, f in again.items()}
    print('the second candidate written again, the same bytes:', same)
    if not all(same.values()):
        sys.exit('the finish\'s own way of writing is not this one: nothing is written')
    shutil.rmtree(G / 'tmp/again')
    newer_ = tifffile.imread(FINAL)
    x, y, r = LAST
    i, j = np.indices(old.shape[:2], sparse=True)
    d = np.hypot(i - y - Y, j - x - X)
    w = np.clip(r - d, 0, 1)                                                    # the newer final whole up to r - 1 px, nothing of it from r px on
    new = old.copy()
    at = w > 0
    new[at] = np.rint(newer_[at] * w[at][:, None] + old[at] * (1 - w[at][:, None])).astype(np.uint16)
    moved = (new != old).any(-1)
    told_ = {'px that differ from the second candidate': int(moved.sum()), 'of them outside the disc': int((moved & (d >= r)).sum()), 'most, steps of 255': round(float(np.abs(new.astype(np.float32) - old).max()) / STEP, 2),
             'px of black ground lit against the newer final': int(((newer_.max(-1) == 0) & (new.max(-1) > 0)).sum())}
    print(told_)
    from colours import height_of, wide
    c = np.s_[y + Y - 8:y + Y + 9, x + X - 8:x + X + 9]
    print('over the ring, newer, second, third:', [wide(height_of(np.asarray(a[c], np.float32) / STEP))[8, 8].round(1).tolist() for a in (newer_, old, new)])
    np.save(OUT / 'finished-candidate-3.npy', new[:, X:X + file('candidate').shape[1]])
    TO.mkdir(exist_ok=True)
    for end, f in files(new, icc, G / 'tmp/third').items():
        shutil.copyfile(f, TO / f'{NAME}{end}')
    shutil.rmtree(G / 'tmp/third')
    print('the file read again equals what was made:', bool((tifffile.imread(TO / f'{NAME}.tif') == new).all()))
    shutil.copyfile(WAS / 'mends.npz', TO / 'mends.npz')
    record = json.loads((WAS / f'{NAME}.tif.made.json').read_text('utf-8'))
    tree = subprocess.run(['git', '-C', str(HERE), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    record |= {'files': {p.name: sha(p) for p in sorted(TO.iterdir()) if p.name.startswith(NAME) and p.suffix in ('.tif', '.jpg')},
               'made of': record['made of'] | {'the second candidate': sha(WAS / f'{NAME}.tif')}, 'scripts': f'experiments/quality-fixes-2026-12-18/qf-mends at {tree}',
               'held back last, in the finished picture and not in mends.npz: x, y, px': LAST, 'against the second candidate': told_}
    ten = [q for v in HOLD.values() for q in v if q not in OWN] + [LAST]
    record['the ten discs of the review and of the second round, x, y, px'] = ten
    print('discs', len(ten), ten)
    (TO / f'{NAME}.tif.made.json').write_text(json.dumps(record, indent=1), 'utf-8')
    for p in sorted(TO.iterdir()):
        print(p, p.stat().st_size, sha(p)[:16])
