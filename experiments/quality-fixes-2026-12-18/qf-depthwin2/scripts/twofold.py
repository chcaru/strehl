"""qf-depthwin2: the two-fold blend in pixel space (the reviewer's product-shaped form of the CHF bound), with the
mask made from pre-fold data (the preview's dump, window3.py's mask.npz), not from finished pictures.

    python -I twofold.py <today dir> <windowed dir> <mask.npz> <out dir> <kind> [feather px, default 2]

kind:
  tight  the window3 mask `m` (core + 4-cell feather, 1 cell towards fused cells), per cell
  wide   every cell the preview's depth gives an interval (`ok`), fused cells as today (as grown, `fused`)
  wide0  as wide with the fused cells not grown (one cell less around each fused glint: the grown set eroded once)
  widesrc as wide, with the preview's source cells (over the sensor ceiling in any frame) also left as today
Per cell values are spread to master pixels by bilinear interpolation between cell centres (16 px cells), then a
fused-cell exclusion is made hard and softened by a Gaussian of sigma `feather` px. Writes <out>/master.tiff
(float32, today * (1 - a) + windowed * a), <out>/blend.npz (a, uint8 x 255) and <out>/mask-acts.npz,
<out>/mask-core.npz (a > 0 and a >= 0.99) for the seam line.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

C = 16


def up(cells, H, W):
    # bilinear between cell centres
    ch, cw = cells.shape
    ys = (np.arange(H) + 0.5) / C - 0.5
    xs = (np.arange(W) + 0.5) / C - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, ch - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, cw - 1)
    y1 = np.clip(y0 + 1, 0, ch - 1)
    x1 = np.clip(x0 + 1, 0, cw - 1)
    fy = np.clip(ys - np.floor(ys), 0, 1)[:, None].astype(np.float32)
    fx = np.clip(xs - np.floor(xs), 0, 1)[None, :].astype(np.float32)
    c = cells.astype(np.float32)
    top = c[y0][:, x0] * (1 - fx) + c[y0][:, x1] * fx
    bot = c[y1][:, x0] * (1 - fx) + c[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def main():
    td, wd, mp, od, kind = sys.argv[1:6]
    fe = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
    T = tifffile.memmap(td + '/master.tiff', mode='r')
    Wm = tifffile.memmap(wd + '/master.tiff', mode='r')
    H, W = T.shape[:2]
    z = np.load(mp)
    fused = z['fused']
    if kind == 'tight':
        a = up(z['m'], H, W)
        fz = fused
    elif kind == 'wide':
        a = up(z['ok'].astype(np.float32), H, W)
        fz = fused
    elif kind == 'wide0':
        a = up(z['ok'].astype(np.float32), H, W)
        fz = ndi.binary_erosion(fused, structure=np.ones((3, 3)), iterations=1)
    elif kind == 'widesrc':
        # also the preview's source cells (a preview frame over the sensor ceiling): glints the fused test misses
        a = up(z['ok'].astype(np.float32), H, W)
        fz = fused | z['src']
    else:
        raise SystemExit('kind: tight, wide, wide0 or widesrc')
    fpx = np.repeat(np.repeat(fz, C, 0), C, 1)[:H, :W]
    keep = np.zeros((H, W), np.float32)
    keep[:fpx.shape[0], :fpx.shape[1]] = (~fpx).astype(np.float32)
    if fe > 0:
        keep = ndi.gaussian_filter(keep, fe)
    a = np.clip(a * keep, 0, 1).astype(np.float32)
    out = pathlib.Path(od)
    out.mkdir(parents=True, exist_ok=True)
    # today's description (its DisplayBaseline: the develop's white) and software tag, so the composite develops
    # at today's white; today's small sidecars are copied beside it.
    tp = tifffile.TiffFile(td + '/master.tiff').pages[0]
    M = tifffile.memmap(out / 'master.tiff', shape=(H, W, 3), dtype=np.float32, photometric='rgb', metadata=None,
                        description=tp.description, software=tp.software, rowsperstrip=9)
    import shutil
    for f in ('stack.json', 'result.depth.json', 'result.depth.tif', 'result.four-shot-groups.json', 'warpmap.txt',
              'highlight-report.jsonl', 'evidence.strehl', 'live.strehl'):
        if pathlib.Path(td, f).exists():
            shutil.copyfile(pathlib.Path(td, f), out / f)
    for y in range(0, H, 512):
        s = slice(y, min(y + 512, H))
        aa = a[s][..., None]
        M[s] = np.asarray(T[s], np.float32) * (1 - aa) + np.asarray(Wm[s], np.float32) * aa
    M.flush()
    del M
    np.savez_compressed(out / 'blend.npz', a=(a * 255 + 0.5).astype(np.uint8))
    for name, sel in (('mask-acts.npz', a > 0.004), ('mask-core.npz', a >= 0.99)):
        np.savez_compressed(out / name, shape=np.array([H, W]), mask=np.packbits(sel.ravel()))
    print('%s %s: blend > 0 on %.4f of the frame, whole on %.4f, mean %.4f; fused cells %d' % (
        od, kind, (a > 0.004).mean(), (a >= 0.99).mean(), a.mean(), fz.sum()))
    with open(out / 'mask-stats.txt', 'w') as f:
        f.write('twofold %s from %s + %s, mask %s, feather %.1f px: blend > 0 %.4f, whole %.4f\n' % (
            kind, td, wd, mp, fe, (a > 0.004).mean(), (a >= 0.99).mean()))


if __name__ == '__main__':
    main()
