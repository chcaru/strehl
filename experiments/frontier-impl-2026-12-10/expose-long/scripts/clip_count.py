"""Lane expose-long: what clips, counted on the RAWs (member 1 of every group).

  python -X faulthandler clip_count.py <archive tool> <capture> <label> <exposure over 3.2 s> <out.json>

Each member-1 frame is restored from its lossless archive into scratch, decoded with rawpy (the visible image copied
inside the context), counted, and the restored ARW deleted. Level = (DN - black) / (white - black), black and white
from the file (512 and 15360 on this body). Counted on the whole active area: the ground is black, so every count is
on the subject.

Per frame and per colour (R, G, B; the two greens summed): sites at or over 0.98 of the range (clipped), over 0.8 (the
restoration's near-clip level). For a shorter capture (exposure ratio r < 1) the same counts at r times the light: the
sites whose level / r reaches 0.98 and 0.8, i.e. what a 3.2 s frame of the same scene would clip, read unclipped; and
how far over the range those sites would sit, in stops (log2(level / r)), binned. The clipped sites' positions
(visible-image row and column, any colour, at most 5000 a frame) are kept for the glint place.
"""
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import rawpy

tool, cap, label, ratio, outp = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5]
TMP = pathlib.Path('C:/strehl-scratch/impl/expose-long/raw') / label
TMP.mkdir(parents=True, exist_ok=True)
STOPS = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 99.0]

files = {}
for ln in (cap / 'events.jsonl').read_text().splitlines():
    e = json.loads(ln)
    if e.get('event') != 'capture_buffered':
        continue
    for f in e['data']['response'].get('files', []):
        if f.get('member_index') == 1 and f.get('tier', 'base') == 'base':
            files[f['plane']] = (f['name'], e['data'].get('target'))
rows = []
for plane in sorted(files):
    name, focus = files[plane]
    arch = cap / (name + '.straw')
    dst = TMP / name
    dst.unlink(missing_ok=True)
    r = subprocess.run([tool, 'restore', str(arch), '--output-dir', str(TMP)], capture_output=True, text=True)
    if r.returncode != 0 or not dst.exists():
        raise SystemExit('restore failed %s: %s %s' % (arch, r.returncode, r.stderr[-400:]))
    with rawpy.imread(str(dst)) as raw:
        img = raw.raw_image_visible.copy()
        cols = raw.raw_colors_visible.copy()
        black = float(np.mean(raw.black_level_per_channel))
        white = float(raw.white_level)
    dst.unlink()
    lev = (img.astype(np.float32) - black) / (white - black)
    row = dict(plane=plane, focus=focus, name=name, black=black, white=white, max=float(lev.max()))
    yy, xx = np.nonzero(lev >= 0.98)
    row['clipped_yx'] = np.c_[yy, xx].tolist()[:5000]
    for cname, cid in (('R', [0]), ('G', [1, 3]), ('B', [2])):
        m = np.isin(cols, cid)
        v = lev[m]
        d = dict(n=int(m.sum()), clip=int((v >= 0.98).sum()), near=int((v >= 0.8).sum()))
        if ratio < 1:
            s = v / ratio
            d['clip_at_long'] = int((s >= 0.98).sum())
            d['near_at_long'] = int((s >= 0.8).sum())
            over = np.log2(np.maximum(s[s >= 0.98], 1e-9))
            d['stops_over'] = np.histogram(over, STOPS)[0].tolist()
        row[cname] = d
    rows.append(row)
    print(label, plane, focus, 'max %.3f' % row['max'],
          ' '.join('%s clip %d near %d%s' % (c, row[c]['clip'], row[c]['near'],
                                             (' long %d/%d' % (row[c]['clip_at_long'], row[c]['near_at_long'])
                                              if ratio < 1 else '')) for c in 'RGB'), flush=True)
shutil.rmtree(TMP, ignore_errors=True)
tot = {}
for c in 'RGB':
    tot[c] = {k: int(sum(r[c][k] for r in rows)) for k in rows[0][c] if k not in ('stops_over',)}
    if ratio < 1:
        tot[c]['stops_over'] = np.sum([r[c]['stops_over'] for r in rows], 0).tolist()
summary = dict(capture=str(cap), label=label, exposure_over_long=ratio, frames=len(rows), stop_bins=STOPS,
               totals=tot, rows=rows)
pathlib.Path(outp).write_text(json.dumps(summary, indent=1) + '\n')
print('totals', json.dumps(tot))
