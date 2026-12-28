"""How far does one cover reach with Relief on? In 16 bits, by strehl develop of the head: the old way and the new; and what a layer, a
region and a key area do. And how deep is a PNG as Pillow hands it to trial.py?"""
from kit import *
import memguard, PIL.Image
OUT = R / 'tmp' / f'far-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'st'; run = made(OUT / 'p'); e = run / 'result.strehl-edits.json'
BASE = {'version': 1, 'global': {'exposure': .4}, 'regions': [], 'hdr': {'reference_white_nits': 203., 'peak_nits': 1000., 'quality': 90, 'speed': 8}}
def pic(bare, relief=.8, end='tiff', **more):
    e.write_text(json.dumps(BASE | more)); p = run / 'result.strehl-relief.json'; p.write_text(json.dumps({'format': 1, 'relief': relief} | ({'bare': True} if bare else {})))
    o = OUT / f'o.{end}'; o.unlink(missing_ok=True); r = subprocess.run([str(HEAD / 'strehl.exe'), 'develop', str(run / 'master.tiff'), '--out', str(o), '--recipe', str(e), '--side-files'], capture_output=True, text=True, encoding='utf-8', env=env(ST, False)); assert o.exists(), r.stderr
    return tifffile.imread(o).astype('i4') if end == 'tiff' else o
C, RAD = (.4, .45), (.012, .018)
H = {'center': C, 'radius': RAD, 'source_offset': [.05, .02], 'enabled': True}
G = {'id': 'r', 'name': 'r', 'note': '', 'feather': .2, 'enabled': True, 'shape': {'kind': 'ellipse', 'center': C, 'radius': RAD}, 'adjustments': {'exposure': 1.5}}
for bare in (False, True):
    a = pic(bare)
    for n, more in (('a cover', {'heals': [H]}), ('a region', {'regions': [G]})):
        b = pic(bare, **more); d = np.abs(a - b).max(-1); y, x = np.nonzero(d); far = np.hypot((x + .5) / 900 - C[0], ((y + .5) / 600 - C[1]) * 600 / 900) > .035
        say(f'Relief {"on the subject" if bare else "the old way   "}, {n}', f'{len(x)} pixels moved, {far.sum()} far from it, the largest far one {d[y[far], x[far]].max() if far.any() else 0} of 65535')
p = pic(True, end='png'); im = PIL.Image.open(p); say('PNG: its depth in the file', p.read_bytes()[24]); say('as Pillow gives it to trial.py', np.asarray(im).dtype)
