"""The commit 51682b6c8 alone. second.py records OUT.json, in both trees: what marks_of says of files and of finished pictures that no retouch touched. second.py lent, in the head: lent marks through a copy that is taken as a bare picture, and light as dark as the ground."""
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

D = sys.modules['bench.develop']
TO = M.OUT / f'second-{sys.argv[1]}'
shutil.rmtree(TO, ignore_errors=True)
TO.mkdir(parents=True)
light = np.zeros((M.H, M.W, 3), np.float32)
for p, c, h in ((None, 'trunk', 0), (M.A, 'a', 14), (M.B, 'b', 12)):
    m = (M.oval() if p is None else M.limb(p, h))[..., None]
    light = light * (1 - m) + m * M.skin(len(c), M.COLOUR[c], M.H, M.W)
a = np.uint16(light.clip(0, 255) * 257)
HEAD = 'picture = "NAME"\npicture_sha256 = "SHA"\n'


def first(name, record, v=a):
    f = TO / name
    tifffile.imwrite(f, v, photometric='rgb', metadata=None, description='a picture')
    if record is not None:
        f.with_name(f.name + '.made.toml').write_text(record.replace('NAME', f.name).replace('SHA', hashlib.sha256(f.read_bytes()).hexdigest()), 'utf-8')
    return f


def said(f):
    q = history.marks_of(pathlib.Path(f))
    return dict(marks=list(q), layers=q.layers, owed=q.owed, not_in_hdr=q.not_in_hdr, unknown=q.unknown)


if sys.argv[1] == 'records':
    rows = {'none': None, 'plain': HEAD, 'an export with layers': HEAD + 'layers = ["toned", "drawn"]\nmarks = ["EXPERIMENT"]\nowed = ["EXPERIMENT", "look"]\nlayers_left_out = ["x"]\nlayers_only_in_sdr = ["y"]\n',
            'debts alone': HEAD + 'owed = ["look"]\n', 'handed': 'handed = ["a merge by a rule", "not timed"]\n' + HEAD, 'a switch': HEAD + 'marks = []\nowed = []\n[[switch]]\nname = "X"\nmarks = ["NOT TIMED"]\npicture = "z"\n',
            'other pixels': 'picture_sha256 = "0"\nlayers = ["toned"]\n', 'does not read': 'layers = [\n', 'a mix of two renders': HEAD + 'marks = ["NOT CLEARED"]\nunknown = ["the shots: nobody says it of both"]\nowed = ["NOT CLEARED"]\n'}
    out = {}
    for k, record in rows.items():
        f = first(k.replace(' ', '-') + '.tiff', record)
        try:
            shown = D.marks_of(D.Finished(f))
        except Exception as e:                          # noqa: BLE001
            shown = f'{type(e).__name__}: {str(e)[:80]}'
        out[k] = dict(file=said(f), shown=shown)
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1), 'utf-8')
    sys.exit(print('told'))

limb = lambda f, p, h: bench.field(f, 'a leg', np.float32(M.limb(p, h + 1)), joints=p)      # noqa: E731
b = a.copy()
b[..., 0] = np.minimum(b[..., 0] * 1.2, 65535)
one, two = (first(f'lender{k}.tif', HEAD + f'layers = ["{w}"]\nmarks = ["NOT CLEARED"]\nhanded = ["a merge handed in"]\nowed = ["look at {k}"]\n', b) for k, w in ((1, 'toned'), (2, 'mixed')))
for name, record in (('no record of its own', None), ('a record of its own', HEAD + 'layers = ["drawn"]\n')):
    f = first(f'{len(name)}.tif', record)
    r = retouch(f, limb(f, M.A, 14), by=retouch.other(one, limb(one, M.A, 14), animal='another'), out=TO / f'r{len(name)}.tif', why='x', sharp=f)
    print(name, '\n  lent once:', said(r.file))
    c = TO / f'copy{len(name)}.tif'                       # as the refusal of an older file says: a copy under another name, taken as a bare picture; its record goes with it
    shutil.copyfile(r.file, c)
    shutil.copyfile(r.file + '.made.toml', str(c) + '.made.toml')
    print('  the copy:', said(c))
    q = retouch(c, (430, 330, 8), out=TO / f'crumb{len(name)}.tif', why='x')
    print('  a crumb covered on the copy:', said(q.file))
    q = retouch(c, limb(c, M.A, 14), by=retouch.other(two, limb(two, M.A, 14), animal='another'), out=TO / f'twice{len(name)}.tif', why='x', sharp=c)
    print('  the copy, with light lent by the second file:', said(q.file))
    s = retouch(r, limb(f, M.B[1:], 12), by=retouch.other(two, limb(two, M.B[1:], 12), animal='another'), out=TO / f'both{len(name)}.tif', why='x', sharp=f)
    print('  no copy, two lenders in a chain:', said(s.file))

print('LIGHT AS DARK AS THE GROUND, over skin')
Y, X = np.mgrid[:M.H, :M.W]
spot = lambda f, x, y, r=25: bench.field(f, 'a spot', np.float32(np.hypot(X - x, Y - y) <= r), joints=[(x - 5, y), (x + 5, y)])      # noqa: E731
dark = a.copy()
dark[300:345, :430] = 0                                 # black that comes in from the side, to the middle of the spot
f, g = first('skin.tif', None), first('dark.tif', None, dark)
for name, part, by in (('given', spot(f, 430, 340), retouch.given(dark, 'x', at=(0, 0))), ('other', spot(f, 430, 340), retouch.other(g, spot(g, 430, 340), animal='x'))):
    r = retouch(f, part, by=by, out=TO / f'{name}-dark.tif', why='x', sharp=f)
    got, m = tifffile.imread(r.file), np.hypot(X - 430, Y - 340) <= 23
    black = m & (dark.max(-1) == 0)
    print(f'  {name}: black px of the light in the mask {int(black.sum())}; there the old picture {int((got == a).all(-1)[black].sum())}, black {int((got.max(-1) == 0)[black].sum())}; said', r.steps[-1]['told'])
