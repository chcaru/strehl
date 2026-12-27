"""Point 5: a stand-in master: the cure's whole master with the mix laid into the three windows. In my folder. Then both through `remake`, which asks first."""
from rv import *
import shutil, tifffile, hashlib, subprocess
D = R / 'stand'; D.mkdir(exist_ok=True); f = D / 'master.tiff'
if not f.exists():
    shutil.copyfile(MASTER['cure'], f); shutil.copyfile(MASTER['cure'].with_name('result.depth.tif'), D / 'result.depth.tif')
    m = tifffile.memmap(f, mode='r+'); W = m.shape[1]; print(m.shape, m.dtype)
    for name in NAMES:
        mix = np.load(R / f'out/mix-{name}.npy'); mask = np.load(R / f'out/mask-{name}.npy'); x, y = inner(name).where(0, 0); h, w = mask.shape
        old = cut(MASTER['cure'], y, x, h, w); new = np.where(mask[..., None] > 0, mix, old).astype(np.float32); m[x:x + w, W - y - h:W - y] = np.rot90(new, -1); m.flush()
        print(name, 'px changed', int((new != old).any(-1).sum()), 'read back the same:', bool((cut(f, y, x, h, w) == new).all()))
    del m
sha = hashlib.sha256()
with open(f, 'rb') as g:
    while p := g.read(1 << 24): sha.update(p)
pathlib.Path(f'{f}.made.toml').write_text(f'format = 0\npicture = "master.tiff"\npicture_sha256 = "{sha.hexdigest()}"\nmarks = ["EXPERIMENT", "MIXED"]\nowed = ["a stand-in of the reviewer: the mix in three windows only"]\n', 'utf-8')
RM = sys.modules['bench.remake']; which = sys.argv[1:] or ['stand', 'cure']
for k in which:
    S = bench.stack(str(f if k == 'stand' else MASTER['cure'])); print(k, S.turn, S.lying)
    try: got = bench.remake('green-scarab-a2', on=S, out=str(R / f'final/{k}.tif'))
    except RM.Asks as why: print('ASKS', len(why.asks)); [print('  ', q, ':', v[:170]) for q, v in why.asks.items()]; (R / f'out/asks-{k}.json').write_text(json.dumps(why.asks), 'utf-8')
