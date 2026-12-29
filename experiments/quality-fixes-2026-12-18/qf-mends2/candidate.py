"""The candidate's folder from a run that was read blind: the files under their name, the sheet, what it was made of, and the px counted from the files alone.

    python -B candidate.py CLEAN COUNT OUT [SAME]        CLEAN: the folder of the clean run. COUNT: the text of clean-count.py. OUT: a new folder
                                                        SAME: the run that took none out, whose file must be CLEAN's to the px

It places nothing. READ-ME.txt is written by hand and lies beside."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import hashlib, json, os, pathlib, re, shutil, subprocess                           # noqa: E401,E402
import numpy as np                                                              # noqa: E402
import tifffile                                                                 # noqa: E402
HERE, G = pathlib.Path(__file__).resolve().parent, 'G:/strehl-work/qf-mends2'
os.environ.update(BENCH_STORE=G + '/store', BENCH_HOME=G + '/store', LOCALAPPDATA=G + '/appdata', APPDATA=G + '/appdata', TEMP=G + '/tmp', TMP=G + '/tmp')
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
sys.dont_write_bytecode = True
from bench import sheet                                                         # noqa: E402

NAME, OLD = 'sternocera-b-deep-mended-CANDIDATE', 'black-jewel-beetle-b-deep'
CHOSEN, MASTER = 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff'
clean, count, out = map(pathlib.Path, sys.argv[1:4])
run, text = json.loads((clean / 'record.json').read_text('utf-8')), count.read_text('utf-8')
if 'passed' not in text or '4. THE MENDS THAT GO OUT WHOLE: 0 of' not in text:
    sys.exit('the count takes mends out, or the deck did not pass: this is not the candidate')


KINDS = re.findall(r'^(?!.*reader).*: (\d+) cards, nearer (\d+), alike (\d+), farther (\d+)$', text, re.M)      # each kind of card, and not the readers once more
read = dict(zip(('cards', 'nearer the shot', 'alike', 'farther'), (sum(int(v[k]) for v in KINDS) for k in range(4))))
slips = {who: int(n) for who, n in re.findall(r'^(\w+ reader), cards [\d to]+: (\d+) slips', text, re.M)}
if len(slips) != 3 or any(slips.values()) or read['farther']:
    sys.exit('a reader slipped, or a card says farther')


def sha(file):
    with open(file, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def differ(a, b, mends=()):
    """The two files alone: how many px differ, by over a step of 255 too, how far the farthest lies past a mend's r, ground px lit and px newly black."""
    a, b = (tifffile.memmap(f, mode='r') for f in (a, b))
    where, step, lit, dark = [], 0, 0, 0
    for y in range(0, a.shape[0], 512):
        p, q = np.asarray(a[y:y + 512], np.int32), np.asarray(b[y:y + 512], np.int32)
        d = np.abs(p - q).max(-1)
        where.append(np.argwhere(d > 0) + (y, 0))
        step += int((d > 257).sum())
        lit += int(((p == 0).all(-1) & (q > 0).any(-1)).sum())
        dark += int(((q == 0).all(-1) & (p > 0).any(-1)).sum())
    where = np.concatenate(where)
    far = np.full(len(where), np.inf)
    for m in mends:
        far = np.minimum(far, np.hypot(where[:, 0] - m['y'], where[:, 1] - m['x']) - m['r'])
    box = [int(v) for v in (*where.min(0)[::-1], *where.max(0)[::-1])] if len(where) else None
    return {'px that differ': len(where), 'by over one step of 255': step, 'the farthest lies past the r of a mend by, px': round(float(far.max()), 1) if mends and len(where) else None,
            'ground px lit': lit, 'newly black': dark, 'all in the box x, y to x, y': box, 'size': list(a.shape), 'the same size and kind': a.shape == b.shape and a.dtype == b.dtype}


mine = clean / 'files' / f'{OLD}.tiff'
if sys.argv[4:]:
    same = differ(mine, pathlib.Path(sys.argv[4]) / 'files' / f'{OLD}.tiff')
    print('the run that took none out:', json.dumps(same))
    if same['px that differ']:
        sys.exit('it does not give the candidate back')
out.mkdir()
for old, new in ((f'{OLD}.tiff', f'{NAME}.tiff'), (f'{OLD}.jpg', f'{NAME}.jpg'), (f'{OLD}-2400.jpg', f'{NAME}-2400.jpg')):
    shutil.copyfile(clean / 'files' / old, out / new)
px = differ(CHOSEN, out / f'{NAME}.tiff', run['mends'])
print(json.dumps(px))
a, b = (tifffile.memmap(f, mode='r') for f in (CHOSEN, out / f'{NAME}.tiff'))
cut = lambda v, m: np.asarray(v[int(m['y'] - m['r']):int(m['y'] + m['r']) + 1, int(m['x'] - m['r']):int(m['x'] + m['r']) + 1], np.float64) / 257
most, apart = sorted(run['mends'], key=lambda m: -np.sqrt(((cut(a, m) - cut(b, m)) ** 2).mean())), []
for m in most:                                                                  # overlapping places show one spot many times
    if len(apart) < 10 and all(np.hypot(m['x'] - q['x'], m['y'] - q['y']) > 160 for q in apart):
        apart.append(m)
sheet(out / 'for-the-owner.png', {'chosen on 26 December': CHOSEN, 'mended, 29 December': out / f'{NAME}.tiff'}, [(f"{m['x']:.0f}, {m['y']:.0f}", (m['x'], m['y'])) for m in apart], size=200,
      head=['The black jewel beetle, its worst lost places mended', 'For this photograph only. A candidate, not placed.',
            f"{len(run['mends'])} places are mended. These are the ten that changed the most, none twice. Drawn 3 times as large."])
head = subprocess.run(['git', '-C', str(HERE), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
window_ = next(p for p in (pathlib.Path(G) / 'store-clean').glob('*/window.json'))
made = {'what': 'the final of 26 December of the black jewel beetle with 115 lost places mended from its own sharp shots; the finish black-jewel-beetle-b-deep, only its last row run again',
        'marks': ['for this photograph only', 'not timed', 'not cleared'], 'places': 'x, y in px of the picture, which are those of the upright merge',
        'files': {p.name: sha(p) for p in sorted(out.iterdir())},
        'made of': {'the final of 26 December': sha(CHOSEN), 'the merge under it': sha(MASTER), 'the kept window': window_.parent.name, 'window.json of it': sha(window_), 'the program strehl': sha('G:/strehl-work/help-run/bin/strehl-main-f09ec43b3.exe')},
        'scripts': f'experiments/quality-fixes-2026-12-18/qf-mends2 at {head}: clean-fill.py, mends.py WINDOW OUT C, clean-count.py, candidate.py',
        'the window covers of the animal': '17.1 %, and the places were searched in 6.8 %', 'against the final of 26 December': px,
        'the blind read': {'the count': sha(count), **read, 'slips on the hidden checks': slips},
        'mends': [{k: m[k] for k in ('x', 'y', 'r', 'planes', 'q')} for m in run['mends']], 'old light kept at': [{k: d[k] for k in ('x', 'y', 'r', 'colour')} for d in run['discs']],
        'tried and taken out by the script': [{'place': v['place'], 'why': v['why']} for v in run['refused']], 'taken out by the blind read': []}
(out / f'{NAME}.tiff.made.json').write_text(json.dumps(made, indent=1), 'utf-8')
