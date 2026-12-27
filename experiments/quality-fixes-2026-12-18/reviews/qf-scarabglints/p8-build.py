"""The refused master, first step: both mixes at the three windows. F: glint pieces from the window's own fold; N: from the new master's cut. Two stand-in masters."""
from rv import *
import shutil, tifffile, hashlib
NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'
assert hashlib.file_digest(open(NEW, 'rb'), 'sha256').hexdigest().startswith('5841a434f4752d4a')
S = {}
for k in 'FN':
    D = R / f'stand{k}'; D.mkdir(exist_ok=True); shutil.copyfile(MASTER['cure'], D / 'master.tiff'); shutil.copyfile(MASTER['cure'].with_name('result.depth.tif'), D / 'result.depth.tif'); S[k] = tifffile.memmap(D / 'master.tiff', mode='r+')
W = S['F'].shape[1]
for name in NAMES:
    w, (x, y), F, cure = his(name); h, wd = w.shape; N = cut(NEW, y, x, h, wd); m = {k: M.rule(v, cure) for k, v in (('F', F), ('N', N))}
    np.save(R / f'out/N-{name}.npy', N); np.save(R / f'out/mask-{name}.npy', m['F'])
    for k, v in (('F', F), ('N', N)):
        mix = np.where(m[k][..., None] > 0, M.mix(v, cure, m[k]), cure).astype(np.float32); np.save(R / f'out/mask{k}-{name}.npy', m[k]); np.save(R / f'out/mix{k}-{name}.npy', mix); S[k][x:x + wd, W - y - h:W - y] = np.rot90(mix, -1); S[k].flush()
    a, b = m['F'] > .5, m['N'] > .5; print(name, 'mask F %.3f %% N %.3f %%; px in one alone %d of %d; whole pieces in one alone %s' % (100 * a.mean(), 100 * b.mean(), (a ^ b).sum(), a.sum(), [int(sum(not q[lab == k].any() for k in range(1, n))) for p, q in ((a, b), (b, a)) for n, lab in [cv2.connectedComponents(p.astype(np.uint8))]]), flush=True)
    d = abs(N - F); c = np.s_[256:-256, 256:-256]; print('   99 % of the window (author\'s cut)', np.quantile(d[c][::3, ::3], .99), 'under the mask', np.quantile(d[a], [.5, .99, .999]), 'most', d[a].max())
del S
for k in 'FN':
    f = R / f'stand{k}/master.tiff'; sha = hashlib.file_digest(open(f, 'rb'), 'sha256').hexdigest(); pathlib.Path(f'{f}.made.toml').write_text(f'format = 0\npicture = "master.tiff"\npicture_sha256 = "{sha}"\nmarks = ["EXPERIMENT", "MIXED"]\nowed = ["a stand-in of the reviewer: mix {k} in three windows only"]\n', 'utf-8')
