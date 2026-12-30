"""The commit 62054bb93 alone: which records are folded, and which speak for the new file. And how often ordinary lent light is told to be as dark as the ground."""
import hashlib
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'probes-retouch'))
import numpy as np
import tifffile

import made as M
from bench import history
from made import bench, retouch

TO = M.OUT / 'stale'
shutil.rmtree(TO, ignore_errors=True)
TO.mkdir(parents=True)
light = np.zeros((M.H, M.W, 3), np.float32)
for p, c, h in ((None, 'trunk', 0), (M.A, 'a', 14), (M.B, 'b', 12)):
    m = (M.oval() if p is None else M.limb(p, h))[..., None]
    light = light * (1 - m) + m * M.skin(len(c), M.COLOUR[c], M.H, M.W)
a = np.uint16(light.clip(0, 255) * 257)
b = a.copy()
b[..., 0] = np.minimum(b[..., 0] * 1.2, 65535)
sha = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()        # noqa: E731
note = lambda f: pathlib.Path(str(f) + '.made.toml')                            # noqa: E731


def first(name, v=a, words='a picture'):
    f = TO / name
    tifffile.imwrite(f, v, photometric='rgb', metadata=None, description=words)
    return f


def limb(f, p, h):
    return bench.field(f, 'a leg', np.float32(M.limb(p, h + 1)), joints=p)


def show(name, f):
    q = history.marks_of(pathlib.Path(f))
    print(f'  {name}: marks {list(q)}; owed {q.owed}; unknown {[w[:70] for w in q.unknown]}; the record names {"this file" if sha(f) in note(f).read_text("utf-8") else "ANOTHER"}')


lender = first('lender.tif', b)
note(lender).write_text(f'picture_sha256 = "{sha(lender)}"\nlayers = ["toned"]\nmarks = ["NOT CLEARED"]\nowed = ["look at 1"]\n', 'utf-8')
bare = first('bare.tif')
old = retouch(bare, limb(bare, M.A, 14), by=retouch.other(lender, limb(lender, M.A, 14), animal='x'), out=TO / 'old.tif', why='x', sharp=bare)
print('THE RECORD OF AN OLDER RETOUCH (marks: toned, lent) beside a file of other bytes, then a crumb covered on it')
line = 'layers = ["drawn"]\nmarks = ["NOT TIMED"]\n'
for name, make in (('the record of the older retouch', lambda f: note(old.file).read_text('utf-8')),
                   ('no hash in it', lambda f: line), ('an empty hash', lambda f: 'picture_sha256 = ""\n' + line),
                   ('the hash in a table alone', lambda f: line + f'[[switch]]\npicture_sha256 = "{sha(f)}"\n'),
                   ('the hash of the same px in other bytes', lambda f: f'picture_sha256 = "{sha(bare)}"\n' + line),
                   ('its own hash', lambda f: f'picture_sha256 = "{sha(f)}"\n' + line), ('its own, in capitals', lambda f: f'picture_sha256 = "{sha(f).upper()}"\n' + line)):
    f = first(name.replace(' ', '-').replace(',', '') + '.tif', words='rendered once more')
    note(f).write_text(make(f), 'utf-8')
    show(name, retouch(f, (430, 330, 8), out=TO / ('c-' + f.name), why='x').file)
print('THE FIRST PICTURE IS WRITTEN ANEW UNDER ITS OLD NAME, its record left; then a further step on the older retouch, and on the picture')
f = first('again.tif')
note(f).write_text(f'picture_sha256 = "{sha(f)}"\n' + line, 'utf-8')
r = retouch(f, (430, 330, 8), out=TO / 'again-1.tif', why='x')
show('before', r.file)
first('again.tif', b)
for name, of in (('the chain', r), ('the picture', f)):
    try:
        show(name, retouch(of, (450, 350, 6), out=TO / f'again-{len(name)}.tif', why='x').file)
    except Exception as e:                              # noqa: BLE001
        print(f'  {name}: {type(e).__name__}: {str(e)[:150]}')
print('A NAME THAT HAS A RECORD LEFT FROM AN OLDER RETOUCH')
note(TO / 'left.tif').write_text(note(old.file).read_text('utf-8'), 'utf-8')
try:
    retouch(bare, (430, 330, 8), out=TO / 'left.tif', why='x')
    print('  TAKEN')
except Exception as e:                                  # noqa: BLE001
    print(f'  {type(e).__name__}: {str(e)[:150]}')
print('ORDINARY LENT LIGHT: what is told of ground')
g = first('far.tif', b)
for h, wide in ((14, 0), (14, 3), (14, 8)):
    named = lambda f, p: bench.field(f, 'a leg', np.float32(M.limb(p, h + 1 + wide)), joints=p)     # noqa: E731
    r = retouch(bare, named(bare, M.A), by=retouch.other(g, named(g, M.A), animal='x'), out=TO / f'o{wide}.tif', why='x', sharp=bare)
    print(f'  named {1 + wide} px wider than the limb:', [t for t in r.steps[-1]['told'] if 'as dark as' in t])
