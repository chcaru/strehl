"""Review qf-restack: whole-frame difference map, published HDR file against fresh, and its regions.

    python -I diffmap.py <a.npy> <b.npy> <out prefix> [--shift dx dy] [--thr codes] [--block 16]

Both inputs are decoded PQ code arrays (uint16, 10 bit, Rec.2020). Per pixel d = the largest of the three
channels' |code_b - code_a| (PQ codes are close to perceptually even, so one threshold serves bright and dark
places alike). Per block of `block` px: the mean of d. A block is flagged when its mean exceeds `thr` codes;
flagged blocks joined by 8-connectivity make a region. For each region: its box, area in blocks, the peak and
mean block value, and three hints measured over the region's pixels (b against a): the change of mean luma
(codes), the ratio of high-pass energy of luma (3x3 box residual; up = crisper or noisier) and the ratio of
chroma high-pass energy (up = more colour speckle). `--shift dx dy` reads b at (x + dx, y + dy) (another capture).

Writes <prefix>-blocks.npy (the block map), <prefix>-regions.txt, <prefix>-map.png (block map, 0..4 thr).
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage


def main():
    a_path, b_path, prefix = sys.argv[1:4]
    args = sys.argv[4:]
    dx = dy = 0
    thr, block = 12.0, 16
    i = 0
    while i < len(args):
        if args[i] == '--shift':
            dx, dy = int(args[i + 1]), int(args[i + 2])
            i += 3
        elif args[i] == '--thr':
            thr = float(args[i + 1])
            i += 2
        elif args[i] == '--block':
            block = int(args[i + 1])
            i += 2
        else:
            raise SystemExit('unknown ' + args[i])
    a = np.load(a_path, mmap_mode='r')
    b = np.load(b_path, mmap_mode='r')
    h, w = a.shape[:2]
    x0, x1 = max(0, -dx), min(w, w - dx)
    y0, y1 = max(0, -dy), min(h, h - dy)
    x0 += (-x0) % block
    y0 += (-y0) % block
    nbx, nby = (x1 - x0) // block, (y1 - y0) // block
    blocks = np.zeros((nby, nbx), np.float32)
    strip = block * 32
    for by0 in range(0, nby, 32):
        by1 = min(nby, by0 + 32)
        ya, yb = y0 + by0 * block, y0 + by1 * block
        pa = np.asarray(a[ya:yb, x0:x0 + nbx * block]).astype(np.int32)
        pb = np.asarray(b[ya + dy:yb + dy, x0 + dx:x0 + dx + nbx * block]).astype(np.int32)
        d = np.abs(pb - pa).max(axis=2).astype(np.float32)
        blocks[by0:by1] = d.reshape(by1 - by0, block, nbx, block).mean((1, 3))
    del strip
    np.save(prefix + '-blocks.npy', blocks)
    flag = blocks > thr
    lab, n = ndimage.label(flag, structure=np.ones((3, 3)))
    rows = []
    for r, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is None:
            continue
        m = lab[sl] == r
        vals = blocks[sl][m]
        bx0, by0 = sl[1].start, sl[0].start
        bx1, by1 = sl[1].stop, sl[0].stop
        px0, py0 = x0 + bx0 * block, y0 + by0 * block
        px1, py1 = x0 + bx1 * block, y0 + by1 * block
        # Hints over the region's box (capped to 1024 px a side around its peak for size).
        pk = np.unravel_index(np.argmax(np.where(m, blocks[sl], -1)), m.shape)
        cx, cy = x0 + (bx0 + pk[1]) * block + block // 2, y0 + (by0 + pk[0]) * block + block // 2
        hx0, hy0 = max(px0, cx - 512), max(py0, cy - 512)
        hx1, hy1 = min(px1, cx + 512), min(py1, cy + 512)
        pa = np.asarray(a[hy0:hy1, hx0:hx1]).astype(np.float32)
        pb = np.asarray(b[hy0 + dy:hy1 + dy, hx0 + dx:hx1 + dx]).astype(np.float32)

        def hints(p):
            luma = p @ np.array([0.2627, 0.6780, 0.0593], np.float32)
            hp = luma - ndimage.uniform_filter(luma, 3)
            chroma = p - luma[..., None]
            chp = chroma - ndimage.uniform_filter(chroma, (3, 3, 1))
            return luma.mean(), float((hp ** 2).mean()), float((chp ** 2).mean())

        la, ha, ca = hints(pa)
        lb, hb, cb = hints(pb)
        rows.append((float(vals.sum()), int(m.sum()), float(vals.max()), float(vals.mean()), px0, py0,
                     px1 - px0, py1 - py0, cx, cy, lb - la, hb / max(ha, 1e-6), cb / max(ca, 1e-6)))
    rows.sort(reverse=True)
    with open(prefix + '-regions.txt', 'w', encoding='utf-8') as f:
        f.write('# %s against %s; block %d px; threshold %.1f codes (mean of the largest channel |delta PQ|); '
                'shift %d %d\n' % (b_path, a_path, block, thr, dx, dy))
        f.write('# blocks: %d; flagged %d (%.2f %%); regions %d; block quantiles p50 %.2f p90 %.2f p99 %.2f '
                'p99.9 %.2f max %.2f\n' % (blocks.size, int(flag.sum()), 100.0 * flag.mean(), len(rows),
                                         *np.percentile(blocks, [50, 90, 99, 99.9]), blocks.max()))
        f.write('# sum area_blocks peak mean x y w h peak_x peak_y dluma hp_ratio chroma_hp_ratio\n')
        for r in rows:
            f.write('%.0f %d %.1f %.1f %d %d %d %d %d %d %+.1f %.2f %.2f\n' % r)
    img = np.clip(blocks / (4 * thr) * 255, 0, 255).astype(np.uint8)
    Image.fromarray(img).save(prefix + '-map.png')
    print(prefix, 'flagged', int(flag.sum()), 'regions', len(rows), 'p99 %.2f max %.2f' % (
        np.percentile(blocks, 99), blocks.max()))


if __name__ == '__main__':
    main()
