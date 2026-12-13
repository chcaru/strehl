"""Review of lane frame-blur: blind panels for judging members by eye.

  python rb_panels.py <codec exe> <out dir>

A stratified sample of groups from the four beetle stacks (fixed seed 20261212):
- n1: 6 groups at random (the still stack);
- n2, n3, n4 each: 3 groups whose worst member the lane scores under 0.85 ("deep"), 3 whose worst flagged member scores
  0.88 to 0.94 ("mild"), 2 with no member flagged ("none"); rule 2 from the lane's members-a.jsonl.gz.
Groups are shuffled and named P01.. ; the members inside each panel are shuffled and lettered A to D. The key
(panel -> stack, plane, member order, stratum) is written to <out>/key.json, which the judge does not open until every
panel is graded.

Each panel: the four members' first green site lattice (native lattice pixels, black subtracted, no interpolation), a
128 x 128 crop at the in-focus place of that group (the 128 px window with the most power above 0.15 cycles per lattice
pixel in the median of the four members, no clipped site), shown at 3 x by pixel repetition (no resampling) in a 2 x 2
grid: A top left, B top right, C bottom left, D bottom right. One display transform per panel: linear over the
panel's 99.5th percentile, clipped, sRGB curve. Origins (lattice coordinates; full-resolution = 2 x) are in the key.
"""
import gzip
import json
import pathlib
import random
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve()
MEM = HERE.parents[2] / 'frame-blur' / 'results' / 'members-a.jsonl.gz'
CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night3')
STACKS = {'n1': 'stack-1797077710177-12054', 'n2': 'stack-1797078314399-12054', 'n3': 'stack-1797078967033-12054',
          'n4': 'stack-1797079348439-12054'}
TMP = pathlib.Path('C:/strehl-scratch/impl/review-blur/tmp')
C = 128
Z = 3


def groups():
    g = {}
    for l in gzip.open(MEM, 'rt'):
        r = json.loads(l)
        if r['tag'] in STACKS and r.get('tier', 'base') == 'base':
            g.setdefault((r['tag'], r['ordinal'], r['group']), []).append(r)
    return {k: sorted(v, key=lambda r: r['member']) for k, v in g.items() if len(v) == 4}


def stratum(mem):
    flags = [m['s'] < 0.94 and m['aniso'] < 0.96 for m in mem]
    w = min(m['s'] for m in mem)
    if not any(flags):
        return 'none'
    if w < 0.85:
        return 'deep'
    if w >= 0.88:
        return 'mild'
    return 'between'


def green(path, codec):
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as r:
            raw = r.raw_image_visible.copy()
            pat = r.raw_pattern.copy()
            desc = r.color_desc.decode()
            black = float(np.mean(r.black_level_per_channel))
            white = float(r.white_level)
        arw.unlink()
    for dy in range(2):
        for dx in range(2):
            if desc[pat[dy, dx]] == 'G':
                return raw[dy::2, dx::2].astype(np.float32) - black, 0.98 * (white - black)


def place(gs, top):
    med = np.median(np.stack(gs), axis=0)
    hp = med - (np.roll(med, 1, 0) + np.roll(med, -1, 0) + np.roll(med, 1, 1) + np.roll(med, -1, 1)) / 4
    e = hp ** 2
    clip = np.max(np.stack(gs), axis=0) >= top
    best, at = -1, None
    h, w = med.shape
    for y in range(256, h - 256 - C, C // 2):
        for x in range(256, w - 256 - C, C // 2):
            if clip[y:y + C, x:x + C].any():
                continue
            v = e[y:y + C, x:x + C].sum() / max(med[y:y + C, x:x + C].mean(), 1.0) ** 2
            if v > best:
                best, at = v, (y, x)
    return at


def main():
    codec, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(20261212)
    g = groups()
    pick = []
    n1 = sorted(k for k in g if k[0] == 'n1')
    pick += [(k, 'still') for k in rnd.sample(n1, 6)]
    for st in ('n2', 'n3', 'n4'):
        ks = sorted(k for k in g if k[0] == st)
        for s, n in (('deep', 3), ('mild', 3), ('none', 2)):
            cand = [k for k in ks if stratum(g[k]) == s]
            pick += [(k, s) for k in rnd.sample(cand, min(n, len(cand)))]
    rnd.shuffle(pick)
    key = {}
    for i, (k, s) in enumerate(pick):
        name = 'P%02d' % (i + 1)
        mem = g[k]
        folder = CAPS / STACKS[k[0]]
        planes = []
        for m in mem:
            gp, top = green(folder / m['frame'], codec)
            planes.append(gp)
        y, x = place(planes, top)
        order = list(range(4))
        rnd.shuffle(order)
        crops = [planes[j][y:y + C, x:x + C] for j in order]
        hi = float(np.percentile(np.stack(crops), 99.5))
        tiles = []
        for c in crops:
            v = np.clip(c / hi, 0, 1)
            v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
            tiles.append(np.kron((v * 255 + 0.5).astype(np.uint8), np.ones((Z, Z), np.uint8)))
        S = C * Z
        img = np.full((2 * S + 4, 2 * S + 4), 255, np.uint8)
        for j, t in enumerate(tiles):
            r0, c0 = (j // 2) * (S + 4), (j % 2) * (S + 4)
            img[r0:r0 + S, c0:c0 + S] = t
        im = Image.fromarray(img).convert('RGB')
        d = ImageDraw.Draw(im)
        for j, L in enumerate('ABCD'):
            r0, c0 = (j // 2) * (S + 4), (j % 2) * (S + 4)
            d.rectangle([c0, r0, c0 + 14, r0 + 14], fill=(255, 255, 0))
            d.text((c0 + 3, r0 + 1), L, fill=(0, 0, 0))
        im.save(out / (name + '.png'))
        key[name] = dict(stack=k[0], ordinal=k[1], group=k[2], stratum=s,
                         letters={L: mem[order[j]]['member'] for j, L in enumerate('ABCD')},
                         frames={L: mem[order[j]]['frame'] for j, L in enumerate('ABCD')},
                         origin_lattice_yx=[y, x], size_lattice=C, zoom=Z, display_max=hi)
        print(name, flush=True)
    (out / 'key.json').write_text(json.dumps(key, indent=1))


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
