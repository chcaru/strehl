"""Reviewer of restore-bright: through-focus of thin structures on single RAW planes.

  python -I tf.py <stack> <render tag> <structures.json> <out.json> [stride]

For every plane of the stack (first shot of each group): the archived RAW is restored into scratch by the
strehl-raw-archive built from the review worktree, decoded with rawpy (raw_image_visible copied inside the context,
active area, black removed per site: the audit's common.decode), and the two green lattices averaged into one
quarter-resolution green image (the same small blur for every plane and both stacks). The restored file is deleted
at once.

Registration: the render's master (green, binned 2 x 2 to the quad grid) is located in the plane with the most
gradient energy in the window by phase correlation over a 384 x 384 quad window about the structures' centre; that
one offset is used for every plane of the stack (focus breathing over this 280-unit slab moves a point by a fraction
of a quad pixel over the window; the per-row search below absorbs the rest).

Per structure (ROI in B5's grid, mapped to the render by its geometry, then to quad px), per row (dir v) or column
(dir h) of the quad ROI: the profile is smoothed by a 3-tap box, its maximum within the ROI is the ridge; background =
median of the profile's outer quarter; integral = sum of (profile - background) within 4 quad px of the ridge;
sharpness = peak (unsmoothed, minus background) over integral. A line blurred to Gaussian sigma s (quad px) has
sharpness about 1 / (sqrt(2 pi) s) once s is over a pixel, so sharpness falls as the plane defocuses. Rows whose
integral is under 6 times the noise of the integral (from the profile's outer quarter) are not used. Per plane:
the median over rows of sharpness, and of peak.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy
import tifffile
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import geom, shift_at  # noqa: E402

ARCHIVE = 'C:/strehl-scratch/impl/wt/review-restore/target/release/strehl-raw-archive.exe'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
TMP = SCR / 'tmp-raw'


def groups(stack):
    out = []
    for line in open(pathlib.Path(stack) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        r = e['data']['response']
        files = sorted(r['files'], key=lambda f: f['member_index'])
        reply = {(f['group_id'], f['member_index']): f for f in r.get('camera_reply', {}).get('files', [])}
        focus = reply.get((files[0]['group_id'], files[0]['member_index']), {}).get('focus')
        out.append(dict(target=e['data'].get('target') or focus, files=[f['name'] for f in files]))
    return out


def decode_green(stack, name):
    TMP.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(stack) / (name + '.straw')
    subprocess.run([ARCHIVE, 'restore', str(src), '--output-dir', str(TMP)], check=True, capture_output=True)
    path = TMP / name
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            sizes = raw.sizes
    finally:
        path.unlink()
    t, l, h, w = sizes.crop_top_margin, sizes.crop_left_margin, sizes.crop_height, sizes.crop_width
    img = img[t:t + h, l:l + w].astype(np.float32)
    greens = []
    for y in (0, 1):
        for x in (0, 1):
            if desc[pat[y, x]] == 'G':
                greens.append(img[y::2, x::2] - black[pat[y, x]])
    return 0.5 * (greens[0] + greens[1])


def row_metrics(win, half):
    out = []
    for p in win:
        n = len(p)
        sm = np.convolve(p, np.ones(3) / 3, 'same')
        k = int(np.argmax(sm[4:n - 4])) + 4
        q = n // 4
        outer = np.r_[p[:q], p[-q:]]
        bg = float(np.median(outer))
        noise = float(np.std(outer))
        lo, hi = max(0, k - half), min(n, k + half + 1)
        integ = float((p[lo:hi] - bg).sum())
        peak = float(p[k] - bg)
        if integ <= 6 * noise * np.sqrt(hi - lo):
            out.append(None)
            continue
        out.append((peak / integ, peak, k))
    return out


def main(stack, tag, spec_path, out_path, stride='1'):
    stride = int(stride)
    spec = json.loads(pathlib.Path(spec_path).read_text())
    g = geom(tag)
    master = tifffile.imread(str(SCR / 'out' / tag / 'master.tiff'), maxworkers=4)
    rois = {}
    for name, s in spec.items():
        y0, y1, x0, x1 = s['roi']
        sy, sx = shift_at(g, (y0 + y1) / 2, (x0 + x1) / 2)
        rois[name] = (y0 + int(round(sy)), y1 + int(round(sy)), x0 + int(round(sx)), x1 + int(round(sx)))
    cy = int(np.mean([(r[0] + r[1]) / 2 for r in rois.values()])) // 2
    cx = int(np.mean([(r[2] + r[3]) / 2 for r in rois.values()])) // 2
    W = 192
    mq = master[2 * (cy - W):2 * (cy + W), 2 * (cx - W):2 * (cx + W), 1].astype(np.float32)
    mq = mq.reshape(2 * W, 2, 2 * W, 2).mean((1, 3))
    del master
    gr = groups(stack)[::stride]
    planes = []
    for k, grp in enumerate(gr):
        green = decode_green(stack, grp['files'][0])
        planes.append(dict(target=grp['target'], win=green[cy - W - 64:cy + W + 64, cx - W - 64:cx + W + 64].copy()))
        print('decoded', grp['files'][0], grp['target'], flush=True)
    def energy(a):
        return float((np.diff(a, axis=0) ** 2).mean() + (np.diff(a, axis=1) ** 2).mean()) / float(a.mean()) ** 2
    best = max(range(len(planes)), key=lambda i: energy(planes[i]['win'][64:-64, 64:-64]))
    ref = planes[best]['win']
    # offset: raw_quad[y + oy, x + ox] = master_quad[y, x]
    a = mq - mq.mean()
    b = ref[64:-64, 64:-64] - ref[64:-64, 64:-64].mean()
    s, err, _ = phase_cross_correlation(a, b, upsample_factor=10, normalization=None)
    oy, ox = -float(s[0]), -float(s[1])
    print('registration: best plane', best, planes[best]['target'], 'offset quad', oy, ox, 'err', err, flush=True)
    res = dict(stack=stack, tag=tag, best_plane=best, offset_quad=[oy, ox], structures={})
    for name, s in spec.items():
        y0, y1, x0, x1 = rois[name]
        qy0 = int(round(y0 / 2 + oy)) - (cy - W - 64)
        qy1 = int(round(y1 / 2 + oy)) - (cy - W - 64)
        qx0 = int(round(x0 / 2 + ox)) - (cx - W - 64)
        qx1 = int(round(x1 / 2 + ox)) - (cx - W - 64)
        curve = []
        for p in planes:
            win = p['win'][qy0:qy1, qx0:qx1]
            if s['dir'] == 'h':
                win = win.T
            m = row_metrics(win, 4)
            curve.append(m)
        rows = len(curve[0])
        per_plane = []
        for p, m in zip(planes, curve):
            ok = [v for v in m if v]
            per_plane.append(dict(target=p['target'], rows=len(ok),
                                  sharp=float(np.median([v[0] for v in ok])) if ok else None,
                                  peak=float(np.median([v[1] for v in ok])) if ok else None))
        # per row: the plane of greatest sharpness and that sharpness
        by_row = []
        for i in range(rows):
            vals = [(curve[j][i][0] if curve[j][i] else np.nan) for j in range(len(planes))]
            by_row.append(vals)
        res['structures'][name] = dict(quad_roi=[qy0, qy1, qx0, qx1], per_plane=per_plane,
                                       by_row=[[None if np.isnan(v) else round(v, 5) for v in r] for r in by_row],
                                       targets=[p['target'] for p in planes])
        print('==', name)
        for q in per_plane:
            print('  %d rows %3d sharp %s peak %s' % (q['target'], q['rows'],
                  'nan' if q['sharp'] is None else '%.4f' % q['sharp'],
                  'nan' if q['peak'] is None else '%.1f' % q['peak']))
    pathlib.Path(out_path).write_text(json.dumps(res) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
