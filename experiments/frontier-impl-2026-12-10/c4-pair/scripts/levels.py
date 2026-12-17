"""Lane c4-pair: RAW levels of the same planes, G2 and G3 against G1 (member 1 of every group), and the lamp inside
each run.

    python -I levels.py

For every plane and tier (base 5 s / 4 s; highlight 0.5 s / 0.4 s; reactive 1/40 s / 1/50 s), member 1 of the group
is restored from its .straw by this worktree's strehl-raw-archive (release build of crates/strehl-raw-codec, into
scratch, deleted at once) and decoded with rawpy (raw_image_visible copied inside the context, cropped to the active
area, black removed per site). Green sites only (both greens), as 64 x 64 blocks of the green lattice. A block is used
when its G1 mean lies in 0.02 (reactive groups: 0.002) to 0.60 of the range above black and no site in it, in any arm, is within 2 DN of the
container's top. Ratio per plane: the median over used blocks of (arm block mean / G1 block mean); also p10 and p90
over blocks. A block ratio moves with the scene placement between captures (stands, sub-pixel shifts), so its spread
is not lamp noise; the median over thousands of blocks is the level. Read only on the captures.
Writes results/levels.json and prints a table.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day8')
ARMS = {'G1': 'stack-1797456971587-91147', 'G2': 'stack-1797458847623-91147', 'G3': 'stack-1797460384426-91147'}
ARCHIVE = pathlib.Path('C:/strehl-scratch/impl/wt/c4-pair/target/release/strehl-raw-archive.exe')
TMP = pathlib.Path('C:/strehl-scratch/impl/c4-pair/tmp-levels')
OUT = pathlib.Path(__file__).resolve().parent.parent / 'results' / 'levels.json'
TOP = 16383
B = 64


def groups(cap):
    out = {}
    for line in open(CAPS / cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        f1 = sorted(d['response']['files'], key=lambda f: f['member_index'])[0]
        sh = d['exposure']['shutter']
        tier = d.get('tier', 'base')
        if tier != 'base':
            tier = 'highlight' if (sh >> 16) / (sh & 0xFFFF) > 0.1 else 'reactive'
        out[(d['ordinal'] + 1, tier)] = dict(name=f1['name'], shutter=(sh >> 16) / (sh & 0xFFFF),
                                             lamp=d.get('lamp', {}).get('on_for_s'), at=e['unix_ms'])
    return out


def green(cap, name):
    TMP.mkdir(parents=True, exist_ok=True)
    src = CAPS / cap / (name + '.straw')
    r = subprocess.run([str(ARCHIVE), 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
    assert r.returncode == 0, (r.returncode, r.stderr)
    path = TMP / name
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            s = raw.sizes
    finally:
        path.unlink()
    t, l, h, w = s.crop_top_margin, s.crop_left_margin, s.crop_height, s.crop_width
    img = img[t:t + h, l:l + w]
    gs, top = [], []
    for y in (0, 1):
        for x in (0, 1):
            if desc[pat[y, x]] == 'G':
                p = img[y::2, x::2]
                gs.append(p.astype(np.float32) - black[pat[y, x]])
                top.append(p >= TOP - 2)
    g = 0.5 * (gs[0] + gs[1])
    clip = top[0] | top[1]
    rng = TOP - float(black.mean())
    return g, clip, rng


def blocks(a):
    H, W = (a.shape[0] // B) * B, (a.shape[1] // B) * B
    return a[:H, :W].reshape(H // B, B, W // B, B)


def main():
    gr = {k: groups(v) for k, v in ARMS.items()}
    rows = []
    for key in sorted(gr['G1']):
        ims = {}
        for arm in ARMS:
            if key not in gr[arm]:
                continue
            ims[arm] = green(ARMS[arm], gr[arm][key]['name'])
        g1, c1, rng = ims['G1']
        m1 = blocks(g1).mean((1, 3))
        anyclip = blocks(c1).any((1, 3))
        for arm in ims:
            anyclip |= blocks(ims[arm][1]).any((1, 3))
        lo = 0.002 if key[1] == 'reactive' else 0.02
        use = (m1 > lo * rng) & (m1 < 0.60 * rng) & ~anyclip
        if not use.any():
            print(key, 'no usable block', flush=True)
            continue
        row = dict(plane=key[0], tier=key[1], used_blocks=int(use.sum()), g1_level=float(np.median(m1[use]) / rng))
        for arm in ims:
            mb = blocks(ims[arm][0]).mean((1, 3))
            r = mb[use] / m1[use]
            row[arm] = dict(median=float(np.median(r)), p10=float(np.percentile(r, 10)),
                            p90=float(np.percentile(r, 90)), shutter=gr[arm][key]['shutter'],
                            lamp_on_s=gr[arm][key]['lamp'], at=gr[arm][key]['at'],
                            level=float(np.median(mb[use]) / rng))
        rows.append(row)
        print(key, row['used_blocks'], ' '.join('%s %.4f' % (a, row[a]['median']) for a in ims), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=1) + '\n')
    for tier in ('base', 'highlight', 'reactive'):
        rr = [r for r in rows if r['tier'] == tier]
        for arm in ('G2', 'G3'):
            v = np.array([r[arm]['median'] for r in rr if arm in r])
            print('%-9s %s/G1 over %d planes: median %.4f mean %.4f min %.4f max %.4f' % (
                tier, arm, len(v), np.median(v), v.mean(), v.min(), v.max()))
        for arm in ARMS:
            lv = np.array([r[arm]['level'] for r in rr if arm in r])
            print('%-9s %s level within run: rms %.2f %% of its median, range %.4f..%.4f' % (
                tier, arm, 100 * np.std(lv / np.median(lv)), lv.min() / np.median(lv), lv.max() / np.median(lv)))


if __name__ == '__main__':
    sys.exit(main())
