"""Marks that go along, and files of the older rule: 769a824d2. REVIEW_TREE=<head> marks.py; first, with REVIEW_TREE=<main>, marks.py old, which leaves files that main's call made.
Asked: a marked picture retouched twice, a retouch of a retouch, under=, .without; a TIFF that says nothing of itself but has other tags or a fourth layer; a mark whose word is part of another; light LENT by a marked file;
and whether a file of rule 'arcs 1' comes out the same when a further step is laid by the head."""
import hashlib
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'probes-retouch'))
import numpy as np
import tifffile

import made as M
from bench import history
from made import bench, retouch

OLD, TO = M.OUT / 'marks-old', M.OUT / 'marks'
light = np.zeros((M.H, M.W, 3), np.float32)
for p, c, h in ((None, 'trunk', 0), (M.A, 'a', 14), (M.B, 'b', 12)):
    m = (M.oval() if p is None else M.limb(p, h))[..., None]
    light = light * (1 - m) + m * M.skin(len(c), M.COLOUR[c], M.H, M.W)
a = np.uint16(light.clip(0, 255) * 257)
limb = lambda f, name, p, h: bench.field(f, name, np.float32(M.limb(p, h + 1)), joints=p)      # noqa: E731
turn = M.A + np.array([(0, 0), (0, 0), (6, -14), (20, -30)])
spot = (430, 330, 8)
if sys.argv[1:] == ['old']:
    shutil.rmtree(OLD, ignore_errors=True)
    OLD.mkdir(parents=True)
    f = OLD / 'first.tif'
    tifffile.imwrite(f, a, photometric='rgb')
    retouch(f, limb(f, 'a', M.A, 14), joints=turn, out=OLD / 'turned.tif', why='x', sharp=f)
    retouch(f, limb(f, 'a', M.A, 14), joints=turn, under=limb(f, 'b', M.B, 12), out=OLD / 'under.tif', why='x', sharp=f)
    retouch(f, spot, out=OLD / 'cover.tif', why='x')
    sys.exit(print('made'))
shutil.rmtree(TO, ignore_errors=True)
TO.mkdir(parents=True)
print('FILES OF THE OLDER RULE, a cover laid on each by the head: px that differ from the older file beyond 40 px from the cover')
Y, X = np.mgrid[:M.H, :M.W]
for name in ('turned', 'under', 'cover'):
    try:
        r = retouch(OLD / f'{name}.tif', (520, 420, 8), out=TO / f'{name}-2.tif', why='y')
        d = np.abs(tifffile.imread(r.file).astype(int) - tifffile.imread(OLD / f'{name}.tif')).max(-1) * (np.hypot(X - 520, Y - 420) > 40)
        print(f'  {name}: {int((d > 0).sum())} px, by up to {d.max() / 257:.1f} steps', flush=True)
    except Exception as e:                              # noqa: BLE001
        print(f'  {name}: {type(e).__name__} {str(e)[:160]}')
RECORD = 'picture = "NAME"\npicture_sha256 = "SHA"\nlayers = ["toned", "moved"]\nmarks = ["EXPERIMENT"]\nhanded = ["a merge handed in"]\nowed = ["look at it once more"]\n'


def first(name, v=a, record=RECORD, **how):
    f = TO / name
    tifffile.imwrite(f, v, photometric='rgb', metadata=None, **how)
    if record:
        f.with_name(f.name + '.made.toml').write_text(record.replace('NAME', f.name).replace('SHA', hashlib.sha256(f.read_bytes()).hexdigest()), 'utf-8')
    return f


def tags(f):
    with tifffile.TiffFile(f) as t:
        q = t.pages[0]
        return {v.name: (str(v.value)[:70] if v.count < 200 else f'{v.count} values') for v in q.tags.values() if 'Strip' not in v.name and 'Tile' not in v.name}, q.shape


print('A CHAIN')
f = first('one.tif', description='a picture, removed from its frame')
print('  first:', list(history.marks_of(f)))
r = retouch(f, limb(f, 'a', M.A, 14), joints=turn, under=limb(f, 'b', M.B, 12), out=TO / 'c1.tif', why='x', sharp=f)
r2 = retouch(r, spot, out=TO / 'c2.tif', why='x')
r3 = retouch(r2.file, (430, 380, 8), out=TO / 'c3.tif', why='x')
r4 = r3.without(1, out=TO / 'c4.tif')
for q in (r, r2, r3, r4):
    said = history.marks_of(pathlib.Path(q.file))
    print('  ', pathlib.Path(q.file).name, list(said), said.owed, [u[:90] for u in said.unknown], '| words:', tags(q.file)[0].get('ImageDescription'))
print('A FILE THAT SAYS NOTHING OF ITSELF, with other tags')
f = first('bare.tif', resolution=(300, 300), software='a program', datetime='2026:12:01 00:00:00', extratags=[(315, 's', 0, 'a person', True), (33432, 's', 0, 'a right', True)])
r = retouch(f, spot, out=TO / 'bare-2.tif', why='x')
was, now = tags(f), tags(r.file)
print('  tags lost or changed:', {k: (v, now[0].get(k)) for k, v in was[0].items() if now[0].get(k) != v})
f = first('alpha.tif', np.dstack([a, np.full(a.shape[:2], 65535, np.uint16)]), extrasamples=['unassalpha'])
try:
    r = retouch(f, spot, out=TO / 'alpha-2.tif', why='x')
    was, now = tags(f), tags(r.file)
    print('  four layers:', was[1], now[1], {k: (v, now[0].get(k)) for k, v in was[0].items() if now[0].get(k) != v})
except Exception as e:                                  # noqa: BLE001
    print('  four layers:', type(e).__name__, str(e)[:200])
print('A MARK WHOSE WORD LIES IN ANOTHER')
f = first('words.tif', record=RECORD.replace('"moved"', '"added"'), description='x\nMarked by Strehl: toned, light that was superadded, EXPERIMENTAL')
r = retouch(f, spot, out=TO / 'words-2.tif', why='x')
print('  words:', repr(tags(r.file)[0]['ImageDescription']), '; marks_of:', list(history.marks_of(pathlib.Path(r.file))))
print('LIGHT LENT BY A MARKED FILE to one that has a record and no mark')
f, lender = first('clean.tif', record='picture = "NAME"\npicture_sha256 = "SHA"\n'), first('marked.tif', record=RECORD.replace('EXPERIMENT', 'NOT CLEARED'))
r = retouch(f, limb(f, 'a', M.A, 14), by=retouch.other(lender, limb(lender, 'a', M.A, 14), animal='a second one'), out=TO / 'lent.tif', why='x', sharp=f)
said, note = history.marks_of(pathlib.Path(r.file)), json.loads(pathlib.Path(r.record).read_text('utf-8'))
print('  marks_of:', list(said), said.owed, [u[:120] for u in said.unknown], '; the step says from:', note['steps'][-1].get('from') or note['steps'][-1].get('who'), '; is NOT CLEARED anywhere in the record?', 'NOT CLEARED' in json.dumps(note))
