"""Where a camera's stack could be called none, and where a stack from arrays could pass for another one or for a camera's.

    python marks.py SCRIPTS SHOTS STORE        BENCH_PROGRAM set; SHOTS: the folder of made_stack"""
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import traceback

import numpy as np

scripts, shots, store = sys.argv[1:4]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

store = pathlib.Path(store)
store.mkdir(exist_ok=True)


def said(f):
    try:
        return 'TAKEN: ' + ' '.join(str(f()).split())[:420]
    except Exception as e:
        return f'{type(e).__name__}: ' + ' '.join(str(e).split())[:420] + ('' if isinstance(e, (ValueError, TypeError, LookupError, OSError, RuntimeError)) and not isinstance(e, (KeyError, IndexError)) else ' <- ' + traceback.format_exc().splitlines()[-3].strip())


def altered(w, change):
    to = pathlib.Path(tempfile.mkdtemp(prefix='altered-', dir=store)) / 'one'
    shutil.copytree(w.folder, to)
    about = json.loads((to / 'window.json').read_text())
    change(about)
    (to / 'window.json').write_text(json.dumps(about))
    (to / 'window.sha256').write_text(hashlib.sha256((to / 'window.json').read_bytes()).hexdigest())
    return to


m = b.made_stack(shots)
c = b.window(m.stack, at=m.places['pit'], size=200, store=store)
print('1. A camera\'s window whose shots lie in archives. The engine names such a shot by the SHA-256 of its content, and a plain one by its size and time (file_identity in window.rs).')
print('   the list of the plain one begins', json.dumps(c.about['stack'])[:70])


def archived(a):
    a['stack'] = [[hashlib.sha256(v.encode()).hexdigest() for v in g] for g in a['stack']]


v = b.window(altered(c, archived), store=store)
print('   marks', v.marks, '\n   print:', repr(v)[:400], '\n   fold:', said(lambda: b.fold(v)), '\n   finish marks:', said(lambda: b.finish(v).marks))
at = m.places['pit']
print('   lost(w, at) of it, with its shots at hand (stack=):', said(lambda: b.lost(v, at, size=96, stack=m.stack)))
print('   lost(w, at) of it:', said(lambda: b.lost(v, at, size=96)))

print('2. Light of one stack given to another of the same planes')
lot = np.random.default_rng(1)
planes = [np.float32(1000 + 200 * np.sin(np.arange(400) / (3 + k))[None, :, None] + 20 * lot.standard_normal((300, 400, 3))) for k in range(8)]
plain = dict(noise=20, white=14848, store=store)
w = b.stack_from(planes, **plain)
for name, k in {'another white, so the light is in another measure': dict(white=1100, noise=20), 'another black': dict(black=500), 'another placement': dict(placement=[(1, 2. * j, 0) for j in range(8)]), 'other planes': None}.items():
    o = b.stack_from([p + 1 for p in planes], **plain) if k is None else b.stack_from(planes, **plain | k)
    print(f'   {name}: finish(w, light=fold(other)):', said(lambda: b.finish(w, light=b.fold(o)).marks))

print('3. A list that names no shots at all: every word of arrays taken out, and the field too; the hash right again')
for name, gone in {'the field stack left out': lambda a: [a.pop('not_a_cameras'), a.pop('stack'), a.update(cover='', domain='', place=[0, 0, 400, 300])],
                   'stack empty': lambda a: [a.pop('not_a_cameras'), a.update(stack=[], cover='', domain='', place=[0, 0, 400, 300])]}.items():
    to = altered(w, gone)
    (to / 'finish.json').unlink()
    print(f'   {name}:', said(lambda: b.window(to, store=store).marks))

print('4. windows(S): planes handed out of a photograph\'s own window, changed, and in again')
whole = b.window(c.folder, turn=0, store=store).wide
a = whole.about
changed = [np.array(p) for p in whole.planes]
for p in changed:
    p[300:500, 300:500] *= 1.0001
mine = pathlib.Path(tempfile.mkdtemp(prefix='own-', dir=store))
f = b.stack_from(changed, white=a['white'] - a['black'], variance=[q[::2, ::2] for q in whole.variance], share=whole.noise, gate=a['thresholds'], pieces=a['per_chunk'], store=mine)
S = b.stack(f.folder / 'not-a-cameras.tiff')
nobodys = mine / 'a-master.tiff'
import tifffile                                                         # noqa: E402
shutil.copyfile(S.master, nobodys)
with tifffile.TiffFile(nobodys, mode='r+b') as t:
    tag = t.pages[0].tags['ImageDescription']
    tag.overwrite(tag.value.replace(" Planes from arrays, not a camera's.", ''))
S = b.stack(nobodys)
S.turn = 0
print('  ', said(lambda: b.windows(S, [store, mine], animal=np.ones(S.size[::-1], bool))))
print('5. keep_recipe:', said(lambda: b.keep_recipe(f.folder, 'a-try', what='a try')))
print('6. renders of a folder that holds such a master beside a camera\'s:', said(lambda: b.renders(S)))
