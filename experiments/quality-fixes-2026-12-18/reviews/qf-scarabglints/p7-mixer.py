"""Point 7: `mix-whole.py` as it stands, its `base` replaced by a stand-in with my folders and a small made pair. No whole master is mixed here."""
from rv import *
import types, shutil, tifffile, hashlib, traceback, tomllib
T = R / 'made'; shutil.rmtree(T, ignore_errors=True); T.mkdir()
b = types.ModuleType('base'); b.__dict__.update(np=np, sys=sys, pathlib=pathlib, cv2=cv2, bench=bench, HERE=LANE, G=T, MASTER={'cure': T / 'cure/master.tiff'}, strip=cut, arms=types.SimpleNamespace(place=lambda n, o: inner(n, o)))
sys.modules['base'] = b; sys.modules['mask'] = M; sys.argv = ['mix-whole.py']; b.sys = types.SimpleNamespace(argv=['x'])
src = (LANE / 'mix-whole.py').read_text('utf-8'); X = types.ModuleType('mixwhole'); X.__file__ = str(LANE / 'mix-whole.py'); exec(compile(src, 'mix-whole.py', 'exec'), X.__dict__)


def tif(p, a):
    p.parent.mkdir(parents=True, exist_ok=True); tifffile.imwrite(p, a, photometric='rgb'); return p


def ran(label, f):
    try: print(f'{label}: went through', f())
    except BaseException as why: print(f'{label}: {type(why).__name__}: {str(why)[:170]}')


# a made pair as the file lies, 1400 x 900 px: dark skin; glints that the cure smears; one across each strip border (512, 1024) and one in the corner
rng = np.random.default_rng(5); H, W = 1400, 900; yy, xx = np.mgrid[:H, :W].astype(np.float32); base = .02 + .01 * np.sin(xx / 37) * np.sin(yy / 51); cure = np.repeat(base[..., None], 3, 2).astype(np.float32); on = cure.copy()
AT = [(512, 200), (511, 450), (513, 700), (1024, 300), (1020, 600), (4, 4), (1396, 890), (300, 300), (536, 820), (488, 60)]
for y, x in AT:
    r = np.hypot(yy - y, xx - x); on += (2.5 * np.exp(-(r / 2.) ** 2))[..., None].astype(np.float32); cure += (.45 / (1 + np.exp((r - 13) / 1.2)))[..., None].astype(np.float32)
P, C, O = tif(T / 'on/master.tiff', on), tif(T / 'cure/master.tiff', cure), tif(T / 'out/master.tiff', cure)
t, c, small = X.lay(P, C, O); got = tifffile.imread(O); m = M.rule(on, cure); want = M.mix(on, cure, m)
print(f'made pair: touched {t}, in one piece {int((m > 0).sum())}; px that differ from one piece {int((got != want).any(-1).sum())}; px outside the mask changed {int((got != cure).any(-1)[m == 0].sum())}; most px in rows beside 512 and 1024: {int((got != want)[500:524].sum() + (got != want)[1012:1036].sum())}')
print('  each glint: the mask over it reaches', [int(np.hypot(*(np.nonzero(m[max(y - 40, 0):y + 40, max(x - 40, 0):x + 40] > .5) - np.array([[min(y, 40)], [min(x, 40)]]))).max()) for y, x in AT], 'px')
for reach in (40, 32, 24, 12):
    keep, M.REACH = M.REACH, reach; shutil.copyfile(C, O); X.lay(P, C, O); print(f'  strips that read {reach} px more: {int((tifffile.imread(O) != want).any(-1).sum())} px differ'); M.REACH = keep
# a long smear: does the growth ever reach past REACH?
on2, cure2 = np.full((1400, 900, 3), .02, np.float32), np.full((1400, 900, 3), .02, np.float32); cure2[300:1100, 440:460] = .5; on2[478:482, 448:452] = 2.
P2, C2 = tif(T / 'on2/master.tiff', on2), tif(T / 'cure2/master.tiff', cure2); shutil.copyfile(C2, O); X.lay(P2, C2, O); w2 = M.mix(on2, cure2, M.rule(on2, cure2)); print('  a smear 800 px long across the border:', int((tifffile.imread(O) != w2).any(-1).sum()), 'px differ')
# a fault AT the border: one row of the new master broken
bad = on.copy(); bad[512] = np.nan; Pb = tif(T / 'nan/master.tiff', bad); shutil.copyfile(C, O); X.lay(Pb, C, O); g = tifffile.imread(O); print(f'  a row of no number in the new master: {int((~np.isfinite(g)).any(-1).sum())} px of the mix are no number; masked as such or not, nothing was said')
# unequal form
shutil.copyfile(C, O); before = hashlib.sha256(O.read_bytes()).hexdigest()
ran('a master 4 rows shorter', lambda: X.lay(tif(T / 'short/master.tiff', on[:-4]), C, O)); ran('a master of 16 bits', lambda: X.lay(tif(T / 'u16/master.tiff', (np.clip(on, 0, 1) * 65535).astype(np.uint16)), C, O))
ran('a master turned by a quarter', lambda: X.lay(tif(T / 'turned/master.tiff', np.rot90(on)), C, O)); q = T / 'packed/master.tiff'; q.parent.mkdir(); tifffile.imwrite(q, on, photometric='rgb', compression='zlib'); ran('a packed master', lambda: X.lay(q, C, O))
print('  the copy was left alone by these:', before == hashlib.sha256(O.read_bytes()).hexdigest())
# the record: does `named` look whose record it is?
full = 'owed = ["STREHL_PYRAMID_ONE_EXPOSURE = on: NOT CLEARED: x", "STREHL_SITE_LIFT_DETAIL = whole: NOT CLEARED: y"]\nmarks = ["NOT CLEARED"]\n'
note = lambda p, s: pathlib.Path(f'{p}.made.toml').write_text(s, 'utf-8')
ran('no record', lambda: X.named(P)); note(P, full); ran('a record that names both', lambda: X.named(P)); note(P, 'picture_sha256 = "' + '0' * 64 + '"\n' + full); ran('MUST REFUSE: a record of another picture (its fingerprint is not this one\'s)', lambda: X.named(P))
note(P, full.replace('"]\nmarks', '", "STREHL_PYRAMID_PITS = two-reads: x", "STREHL_GLINT_LAYER = off: z"]\nmarks')); ran('MUST REFUSE: a record with other switches besides', lambda: X.named(P)); note(P, full.replace('= whole', '= sizes')); ran('must refuse: the other word of the switch', lambda: X.named(P))
# the record that it writes, read as `remake` reads it
note(P, 'picture_sha256 = "' + hashlib.sha256(P.read_bytes()).hexdigest() + '"\n' + full); shutil.copyfile(C, O); real = X.sha; cure_sha = 'b0a110484868baa40518e2f8739b2291aad39d3429c2d594ea2fe343a0f7f3b6'; X.sha = lambda p: cure_sha if pathlib.Path(p) == C else real(p)
t, c, small = X.lay(P, C, O); X.record(P, O, t, c); d = tomllib.loads(pathlib.Path(f'{O}.made.toml').read_text('utf-8')); print('record:', {k: (v if len(str(v)) < 120 else f'{len(v)} lines') for k, v in d.items()}); print('  its fingerprint is the file\'s:', d['picture_sha256'] == hashlib.sha256(O.read_bytes()).hexdigest())
RM = sys.modules['bench.remake']; ran('remake\'s own reading of it', lambda: RM.debts(RM.Finish('green-scarab-a2'), types.SimpleNamespace(master=O), d['picture_sha256'])[0::2])
import psutil; print('peak of this process, GB', round(psutil.Process().memory_info().peak_pagefile / 2 ** 30, 2)); shutil.rmtree(T)
