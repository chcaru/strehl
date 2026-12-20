"""qf-restack, green-gold scarab: the review of the desktop's new master AFTER the re-stack and BEFORE any
export (the root's decision of 2026-12-20). Reads masters only; writes into this lane's scratch.

    python -I ggs-check.py controls            run every control, fix the regions (before the new master exists)
    python -I ggs-check.py check <new master.tiff> <run render.log>
    python -I ggs-check.py crops <new master.tiff>

Files (all read only):
  REF  704a43aa..., candidate 22, empty cutoff store (harlequin seed), lift path on (pinned auto)
  OFF  3e15e96f..., candidate 22 with the pinned switch off: the flames present, same engine and fit as REF
  OLD  29aa2e72..., the owner's library master of 2026-12-05 (what the library shows now)
  GSA / GSB  the green scarab's c20 masters af2f8af5... (seed fit) and b387097f... (the owner's store, butterfly
       fit): the same change of fit as expected here, on another capture, and nothing else (the review
       reproduced GSB with a private store holding only the butterfly fit). The real positive control.

Measures and bounds, fixed before the new master exists (a positive control that fails stops the lane; no
bound is retuned after the new master is looked at):
  M1  low-frequency level, 64 px tiles where REF's mean luminance >= 0.002: d = max over channels of
      |mean_new - mean_ref| / (mean_ref + 0.002). PASS iff max d <= B1 = max(0.01, 2 x max d of GSB against GSA).
      A restoration fit is a zero-phase filter that keeps a tile's mean; a changed level, tone or framing does not.
      Fails on: OFF (the lift moves stripe tiles by several per cent) and on a 1 px shift.
  M1b placement: phase correlation of green on 9 textured 512 px tiles of REF. PASS iff every |shift| <= 0.1 px.
      Fails on: REF rolled by 1 px.
  M2  flame colour: footprint F = pixels where REF and OFF differ by 0.05 of white or more in any channel; 64 px
      tiles with >= 20 F pixels; per tile the mean colour of the F pixels as chromaticity (rgb / sum); d_ref and
      d_off are L1 chromaticity distances of new against REF and OFF. A tile is lift-like iff d_ref < 0.5 d_off.
      PASS iff >= 90 % of tiles are lift-like, the tiles holding (4849, 4809) and (4907, 4576) are lift-like, and
      the violet counter (largest channel >= 1, green under 0.85 of red and of blue) finds no component of 50 px
      or more. Fails on: OFF itself (0 % lift-like; two components over 50 px).
  M3  ground: mean BT.709 luminance of each 256 px corner. PASS iff every corner <= 1.2 x REF's + 1e-5 and the
      darkest corner is under 0.000162 (the seeded key's threshold measured on a fresh 12-05 master).
      Fails on: REF + 0.001.
  M4  specks, 256 px tiles: (a) dark pits, max channel under 0.1 of its 5 x 5 mean where that mean >= 0.05;
      (b) colour swing, chromaticity off its 5 x 5 mean by more than 0.25 where the max channel >= 0.02.
      A tile is flagged iff count_new > 1.5 x count_ref + 20 for (a) or (b). PASS iff no tile is flagged.
      Fails on: REF with 30 planted magenta specks and 30 planted 2 x 2 black pits in one lit tile.
  Synthetic positive: REF sharpened by a zero-phase unsharp mask (sigma 1 px, amount 0.3) must pass all.
"""
import hashlib
import json
import pathlib
import re
import sys
import time

import numpy as np
import tifffile
from scipy import ndimage as ndi

S = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack')
OUT = S / 'ggs'
REF = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22\work\c22-ggs-unset\out\master.tiff')
OFF = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22\work\c22-ggs-off\out\master.tiff')
OLD = pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0\master.tiff')
GSA = pathlib.Path(r'C:\strehl-scratch\impl\restack\green-scarab\master.tiff')
GSB = pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1797682068740-2892-0\master.tiff')
HASH = {'REF': '704a43aa6ca5333775b399f5989e60e9fdccb371ff949db455d1c2cc7840c87f',
        'OFF': '3e15e96f0d2c5e6d79d5c07b36cfa605f80a7bec702decb789b8a73ba791643a',
        'OLD': '29aa2e72', 'GSA': 'af2f8af5f5405132', 'GSB': 'b387097f5351598a'}
PATCHES = [(4849, 4809), (4907, 4576)]
Y709 = np.array([0.2126, 0.7152, 0.0722], np.float32)
BAND = 1024


def log(line, f=None):
    print(line, flush=True)
    if f:
        with open(f, 'a', encoding='utf-8') as h:
            h.write(line + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def load(p):
    return np.asarray(tifffile.memmap(str(p), mode='r'), dtype=np.float32)


# ---- M1: tile means -------------------------------------------------------------------------------------------
def tile_means(a, t=64):
    h, w = a.shape[0] // t * t, a.shape[1] // t * t
    return a[:h, :w].reshape(h // t, t, w // t, t, 3).mean((1, 3), dtype=np.float64)


def m1(new, ref):
    mn, mr = tile_means(new), tile_means(ref)
    lit = (mr @ Y709.astype(np.float64)) >= 0.002
    d = (np.abs(mn - mr) / (mr + 0.002)).max(-1)
    d = np.where(lit, d, 0)
    k = np.unravel_index(int(np.argmax(d)), d.shape)
    return float(d.max()), (int(k[1]) * 64, int(k[0]) * 64), int(lit.sum())


# ---- M1b: placement ----------------------------------------------------------------------------------------------
def pick_textured(ref, n=9, s=512, gap=1024):
    g = ref[..., 1]
    e = []
    for y in range(0, g.shape[0] - s, s):
        for x in range(0, g.shape[1] - s, s):
            b = g[y:y + s, x:x + s]
            if b.max() > 0.9 or b.mean() < 0.01:  # textured, lit, without glints
                continue
            e.append((float(np.abs(np.diff(b, axis=1)).mean() / (b.mean() + 1e-4)), x, y))
    e.sort(reverse=True)
    out = []
    for _, x, y in e:
        if all(abs(x - u) >= gap or abs(y - v) >= gap for u, v in out):
            out.append((x, y))
        if len(out) == n:
            break
    return out


def shift(a, b):
    """Sub-pixel shift of b against a by phase correlation (parabolic peak), in pixels (dx, dy)."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa, fb = np.fft.fft2((a - a.mean()) * win), np.fft.fft2((b - b.mean()) * win)
    r = fb * np.conj(fa)
    c = np.real(np.fft.ifft2(r / (np.abs(r) + 1e-12)))
    py, px = np.unravel_index(int(np.argmax(c)), c.shape)
    out = []
    for p, axis in ((px, 1), (py, 0)):
        n = c.shape[axis]
        idx = [py, px]
        vals = []
        for o in (-1, 0, 1):
            idx2 = list(idx)
            idx2[axis] = (p + o) % n
            vals.append(c[idx2[0], idx2[1]])
        den = vals[0] - 2 * vals[1] + vals[2]
        sub = 0.5 * (vals[0] - vals[2]) / den if den != 0 else 0.0
        q = p if p <= n // 2 else p - n
        out.append(q + sub)
    return out


def m1b(new, ref, tiles):
    worst, rows = 0.0, []
    for x, y in tiles:
        dx, dy = shift(ref[y:y + 512, x:x + 512, 1].astype(np.float64), new[y:y + 512, x:x + 512, 1].astype(np.float64))
        rows.append((x, y, round(dx, 3), round(dy, 3)))
        worst = max(worst, abs(dx), abs(dy))
    return worst, rows


# ---- M2: flame colour -------------------------------------------------------------------------------------------
def footprint(ref, off):
    return np.abs(ref - off).max(-1) >= 0.05


def chroma(v):
    return v / max(float(v.sum()), 1e-9)


def m2_tiles(fp, t=64):
    h, w = fp.shape[0] // t * t, fp.shape[1] // t * t
    cnt = fp[:h, :w].reshape(h // t, t, w // t, t).sum((1, 3))
    ys, xs = np.nonzero(cnt >= 20)
    return [(int(x) * t, int(y) * t) for y, x in zip(ys, xs)]


def m2(new, ref, off, fp, tiles, t=64):
    like, rows = 0, []
    must = {(px // t * t, py // t * t) for px, py in PATCHES}
    must_ok = True
    for x, y in tiles:
        m = fp[y:y + t, x:x + t]
        cn = chroma(new[y:y + t, x:x + t][m].mean(0))
        cr = chroma(ref[y:y + t, x:x + t][m].mean(0))
        co = chroma(off[y:y + t, x:x + t][m].mean(0))
        dr, do = float(np.abs(cn - cr).sum()), float(np.abs(cn - co).sum())
        ok = dr < 0.5 * do
        like += ok
        if (x, y) in must:
            must_ok &= ok
        rows.append((x, y, int(m.sum()), round(dr, 4), round(do, 4), ok))
    return like / max(len(tiles), 1), must_ok, rows


def violet_big(a, lo=1.0):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (np.maximum(np.maximum(r, g), b) >= lo) & (g < 0.85 * r) & (g < 0.85 * b)
    lab, n = ndi.label(m, structure=np.ones((3, 3), bool))
    if n == 0:
        return 0, 0, []
    sizes = np.bincount(lab.ravel())[1:]
    big = [(int(s), i + 1) for i, s in enumerate(sizes) if s >= 50]
    out = []
    for s, i in big:
        ys, xs = np.nonzero(lab == i)
        out.append((s, int(xs.mean()), int(ys.mean())))
    return int(m.sum()), len(big), out


# ---- M3: ground corners -----------------------------------------------------------------------------------------
def corners(a):
    H, W = a.shape[:2]
    return [float((a[y:y + 256, x:x + 256] @ Y709).mean())
            for y, x in ((0, 0), (0, W - 256), (H - 256, 0), (H - 256, W - 256))]


def m3(new, ref):
    cn, cr = corners(new), corners(ref)
    ok = all(n <= 1.2 * r + 1e-5 for n, r in zip(cn, cr)) and min(cn) < 0.000162
    return ok, cn, cr


# ---- M4: specks -------------------------------------------------------------------------------------------------
def speck_counts(a, t=256):
    H, W = a.shape[0] // t * t, a.shape[1] // t * t
    pits = np.zeros((H // t, W // t), np.int64)
    swing = np.zeros_like(pits)
    for y0 in range(0, H, BAND):
        y1 = min(y0 + BAND, H)
        lo, hi = max(y0 - 4, 0), min(y1 + 4, a.shape[0])
        b = a[lo:hi, :W]
        mx = b.max(-1)
        u = ndi.uniform_filter(mx, 5, mode='nearest')
        p = (mx < 0.1 * u) & (u >= 0.05)
        s = b.sum(-1, keepdims=True)
        ch = b / np.maximum(s, 1e-9)
        dev = np.zeros(mx.shape, np.float32)
        for c in range(3):
            dev = np.maximum(dev, np.abs(ch[..., c] - ndi.uniform_filter(ch[..., c], 5, mode='nearest')))
        w = (dev > 0.25) & (mx >= 0.02)
        o = y0 - lo
        for arr, m in ((pits, p), (swing, w)):
            m = m[o:o + (y1 - y0)]
            arr[y0 // t:y1 // t] += m.reshape((y1 - y0) // t, t, W // t, t).sum((1, 3))
    return pits, swing


def m4(new, ref, cache=None):
    pn, sn = speck_counts(new)
    pr, sr = cache if cache is not None else speck_counts(ref)
    fp = pn > 1.5 * pr + 20
    fs = sn > 1.5 * sr + 20
    rows = [('pits', int(x) * 256, int(y) * 256, int(pn[y, x]), int(pr[y, x])) for y, x in zip(*np.nonzero(fp))]
    rows += [('swing', int(x) * 256, int(y) * 256, int(sn[y, x]), int(sr[y, x])) for y, x in zip(*np.nonzero(fs))]
    return not rows, rows, (int(pn.sum()), int(pr.sum()), int(sn.sum()), int(sr.sum()))


# ---- the whole review --------------------------------------------------------------------------------------------
def review(name, new, ref, off, fp, reg, b1, f, speck_cache=None):
    d1, at1, nlit = m1(new, ref)
    s1, rows1b = m1b(new, ref, [tuple(t) for t in reg['textured']])
    like, must_ok, rows2 = m2(new, ref, off, fp, [tuple(t) for t in reg['flame_tiles']])
    vpx, vbig, vlist = violet_big(new)
    ok3, cn, cr = m3(new, ref)
    ok4, rows4, tot4 = m4(new, ref, speck_cache)
    res = {
        'M1': (d1 <= b1, 'max d %.4f at %s over %d lit tiles (bound %.4f)' % (d1, at1, nlit, b1)),
        'M1b': (s1 <= 0.1, 'worst |shift| %.3f px; %s' % (s1, rows1b)),
        'M2': (like >= 0.9 and must_ok and vbig == 0,
               'lift-like %.1f %% of %d tiles; patch tiles lift-like %s; violet px %d, components >= 50 px %d %s' % (
                   100 * like, len(rows2), must_ok, vpx, vbig, vlist[:4])),
        'M3': (ok3, 'corners new %s ref %s' % (['%.6f' % c for c in cn], ['%.6f' % c for c in cr])),
        'M4': (ok4, 'flagged tiles %d %s; totals pits new/ref %d/%d swing new/ref %d/%d' % (
            len(rows4), rows4[:6], *tot4)),
    }
    verdict = all(v[0] for v in res.values())
    for k, (ok, txt) in res.items():
        log('%s %-4s %s  %s' % (name, k, 'PASS' if ok else 'FAIL', txt), f)
    log('%s VERDICT %s' % (name, 'PASS' if verdict else 'FAIL'), f)
    return verdict, res, rows2


def controls():
    OUT.mkdir(exist_ok=True)
    f = OUT / 'controls.txt'
    log('== controls %s' % time.strftime('%Y-%m-%d %H:%M:%S'), f)
    for k, p in (('REF', REF), ('OFF', OFF), ('GSA', GSA), ('GSB', GSB), ('OLD', OLD)):
        h = sha(p)
        good = h.startswith(HASH[k])
        log('%s %s sha256 %s %s' % (k, p, h, 'as expected' if good else 'NOT AS EXPECTED'), f)
        if not good:
            raise SystemExit('stop: %s is not the expected file' % k)
    # The real positive control's M1 sets B1; its M1b and M4 must pass.
    ga, gb = load(GSA), load(GSB)
    dgs, at, nlit = m1(gb, ga)
    b1 = max(0.01, 2 * dgs)
    log('GS pair M1 max d %.4f at %s over %d lit tiles -> B1 = %.4f' % (dgs, at, nlit, b1), f)
    gtiles = pick_textured(ga)
    sgs, rows = m1b(gb, ga, gtiles)
    log('GS pair M1b worst %.3f px %s -> %s' % (sgs, rows, 'PASS' if sgs <= 0.1 else 'FAIL'), f)
    ok4, rows4, tot4 = m4(gb, ga)
    log('GS pair M4 %s flagged %s totals %s' % ('PASS' if ok4 else 'FAIL', rows4[:6], tot4), f)
    del ga, gb
    ref, off = load(REF), load(OFF)
    fp = footprint(ref, off)
    reg = {'b1': b1, 'textured': pick_textured(ref), 'flame_tiles': m2_tiles(fp), 'footprint_px': int(fp.sum())}
    # Crop places, by rule: the two flame tiles with the most footprint at least 300 px from the patches; a
    # fine-detail window (400 px, no channel over 0.6, mean green >= 0.02, most fine-band energy); the darkest corner.
    cnt = sorted(((int(fp[y:y + 64, x:x + 64].sum()), x, y) for x, y in reg['flame_tiles']), reverse=True)
    fl = []
    for n, x, y in cnt:
        if all(abs(x - px) + abs(y - py) >= 300 for px, py in PATCHES) and all(
                abs(x - u) + abs(y - v) >= 400 for u, v in fl):
            fl.append((x, y))
        if len(fl) == 2:
            break
    best = None
    g = ref[..., 1]
    for y in range(0, ref.shape[0] - 400, 200):
        for x in range(0, ref.shape[1] - 400, 200):
            blk = ref[y:y + 400, x:x + 400]
            if blk.max() > 0.6 or blk[..., 1].mean() < 0.02:
                continue
            gb_ = g[y:y + 400, x:x + 400]
            e = float(np.abs(gb_ - ndi.gaussian_filter(gb_, 2)).mean() / gb_.mean())
            if best is None or e > best[0]:
                best = (e, x, y)
    cr = corners(ref)
    H, W = ref.shape[:2]
    corner_xy = [(0, 0), (W - 256, 0), (0, H - 256), (W - 256, H - 256)][int(np.argmin(cr))]
    reg['crops'] = {'violet-patch': [PATCHES[0][0] - 200, PATCHES[0][1] - 200, 400],
                    'flame-1': [fl[0][0] + 32 - 200, fl[0][1] + 32 - 200, 400],
                    'flame-2': [fl[1][0] + 32 - 200, fl[1][1] + 32 - 200, 400],
                    'fine-detail': [best[1], best[2], 400],
                    'ground-corner': [corner_xy[0], corner_xy[1], 256]}
    (OUT / 'regions.json').write_text(json.dumps(reg, indent=1), encoding='utf-8')
    log('regions: footprint %d px, %d flame tiles, %d textured tiles; crops %s' % (
        reg['footprint_px'], len(reg['flame_tiles']), len(reg['textured']), reg['crops']), f)
    speck_ref = speck_counts(ref)
    np.savez(OUT / 'speck-ref.npz', pits=speck_ref[0], swing=speck_ref[1])
    all_ok = True
    # REF against itself: must pass. OFF: must fail M2 (and M1 if the lift moves levels).
    for name, arr, want in (('REF-self', ref, True), ('OFF', off, False)):
        v, res, _ = review('control ' + name, arr, ref, off, fp, reg, b1, f, speck_ref)
        all_ok &= (v == want)
        if name == 'OFF':
            all_ok &= not res['M2'][0]
    # Synthetic arms (one copy at a time).
    sh = ref + 0.3 * (ref - np.stack([ndi.gaussian_filter(ref[..., c], 1.0) for c in range(3)], -1))
    v, _, _ = review('control sharpened', sh, ref, off, fp, reg, b1, f, speck_ref)
    all_ok &= v
    del sh
    rolled = np.roll(ref, 1, axis=1)
    v, res, _ = review('control rolled-1px', rolled, ref, off, fp, reg, b1, f, speck_ref)
    all_ok &= (not res['M1b'][0])
    del rolled
    lifted = ref + 0.001
    v, res, _ = review('control ground+0.001', lifted, ref, off, fp, reg, b1, f, speck_ref)
    all_ok &= (not res['M3'][0])
    del lifted
    sp = ref.copy()
    lit = [(x, y) for x, y in reg['textured']][0]
    rng = np.random.default_rng(7)
    for _ in range(30):
        x, y = lit[0] + int(rng.integers(8, 240)), lit[1] + int(rng.integers(8, 240))
        sp[y:y + 3, x:x + 3] = (0.6, 0.02, 0.6)
        x, y = lit[0] + int(rng.integers(8, 240)), lit[1] + int(rng.integers(8, 240))
        sp[y:y + 2, x:x + 2] = 0.0
    v, res, _ = review('control planted-specks', sp, ref, off, fp, reg, b1, f, speck_ref)
    all_ok &= (not res['M4'][0])
    del sp
    log('CONTROLS %s' % ('ALL AS REQUIRED' if all_ok else 'NOT AS REQUIRED: stop and report'), f)


def check(new_path, render_log):
    f = OUT / 'check.txt'
    log('== check %s' % time.strftime('%Y-%m-%d %H:%M:%S'), f)
    h = sha(new_path)
    log('new master %s sha256 %s' % (new_path, h), f)
    for line in pathlib.Path(render_log).read_text(encoding='utf-8', errors='replace').splitlines():
        if 'event=optical-restore' in line or re.search(r'cutoffs R/G/B', line):
            log('cutoff (from %s): %s' % (render_log, line.strip()[:400]), f)
    if h == HASH['REF']:
        log('EQUAL to 704a43aa: proceed to the exports', f)
        return
    reg = json.loads((OUT / 'regions.json').read_text(encoding='utf-8'))
    z = np.load(OUT / 'speck-ref.npz')
    new, ref, off = load(new_path), load(REF), load(OFF)
    fp = footprint(ref, off)
    v, _, rows2 = review('NEW', new, ref, off, fp, reg, reg['b1'], f, (z['pits'], z['swing']))
    with open(OUT / 'm2-tiles.tsv', 'w') as t:
        t.write('x\ty\tfootprint_px\td_ref\td_off\tlift_like\n')
        for r in rows2:
            t.write('\t'.join(str(c) for c in r) + '\n')
    log('DECISION: %s' % ('proceed to the exports' if v else 'STOP before the exports; close the desktop; report'), f)


def judge(new_path):
    """The root's decision A (2026-12-20): P judged by M2, M3 and M4 against REF with the header's bounds; M1 and
    M1b dropped (hash equality with the desktop's master replaces them)."""
    f = OUT / 'judge-p.txt'
    log('== judge P %s' % time.strftime('%Y-%m-%d %H:%M:%S'), f)
    log('P %s sha256 %s' % (new_path, sha(new_path)), f)
    reg = json.loads((OUT / 'regions.json').read_text(encoding='utf-8'))
    z = np.load(OUT / 'speck-ref.npz')
    new, ref, off = load(new_path), load(REF), load(OFF)
    fp = footprint(ref, off)
    like, must_ok, rows2 = m2(new, ref, off, fp, [tuple(t) for t in reg['flame_tiles']])
    vpx, vbig, vlist = violet_big(new)
    ok2 = like >= 0.9 and must_ok and vbig == 0
    log('M2 %s lift-like %.1f %% of %d tiles; patch tiles lift-like %s; violet px %d, components >= 50 px %d %s' % (
        'PASS' if ok2 else 'FAIL', 100 * like, len(rows2), must_ok, vpx, vbig, vlist[:4]), f)
    for x, y, n, dr, do, ok in rows2:
        if (x, y) in {(px // 64 * 64, py // 64 * 64) for px, py in PATCHES}:
            log('   patch tile (%d,%d): footprint %d px, d_ref %.4f, d_off %.4f' % (x, y, n, dr, do), f)
    ok3, cn, cr = m3(new, ref)
    log('M3 %s corners P %s ref %s' % ('PASS' if ok3 else 'FAIL', ['%.6f' % c for c in cn], ['%.6f' % c for c in cr]),
        f)
    ok4, rows4, tot4 = m4(new, ref, (z['pits'], z['swing']))
    log('M4 %s flagged tiles %d %s; totals pits P/ref %d/%d swing P/ref %d/%d' % (
        'PASS' if ok4 else 'FAIL', len(rows4), rows4[:6], *tot4), f)
    with open(OUT / 'judge-p-m2-tiles.tsv', 'w') as t:
        t.write('x\ty\tfootprint_px\td_ref\td_off\tlift_like\n')
        for r in rows2:
            t.write('\t'.join(str(c) for c in r) + '\n')
    log('P VERDICT %s' % ('PASS' if ok2 and ok3 and ok4 else 'FAIL'), f)


def crops(new_path):
    sys.path.insert(0, str(S / 'scripts'))
    from rv import show709  # noqa: E402
    from PIL import Image
    reg = json.loads((OUT / 'regions.json').read_text(encoding='utf-8'))
    cd = OUT / 'crops'
    cd.mkdir(exist_ok=True)
    old, new = tifffile.memmap(str(OLD), mode='r'), tifffile.memmap(str(new_path), mode='r')
    caps = []
    for name, (x, y, s) in reg['crops'].items():
        for t in (('T1', 'T3') if name.startswith(('violet', 'flame')) else ('T2',) if name == 'ground-corner'
                  else ('T1',)):
            panels = [show709(np.asarray(m[y:y + s, x:x + s], np.float32), t) for m in (old, new)]
            img = np.concatenate([panels[0], np.full((s, 4, 3), 255, np.uint8), panels[1]], 1)
            fn = cd / ('ggs-%s-x%d-y%d-s%d-%s-old-new.png' % (name, x, y, s, t))
            Image.fromarray(img).save(fn)
            caps.append('%s: %s, origin (%d, %d), %d px native, %s; left the library master of 12-05 (29aa2e72), '
                        'right the new master' % (fn.name, name, x, y, s, t))
    (cd / 'captions.txt').write_text('\n'.join(caps) + '\n', encoding='utf-8')
    print('\n'.join(caps))


if __name__ == '__main__':
    {'controls': lambda: controls(), 'check': lambda: check(sys.argv[2], sys.argv[3]),
     'crops': lambda: crops(sys.argv[2]), 'judge': lambda: judge(sys.argv[2])}[sys.argv[1]]()
