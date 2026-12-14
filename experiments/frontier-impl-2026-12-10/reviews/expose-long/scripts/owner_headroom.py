"""Review of lane expose-long: the owner's library captures (projects.json) - base exposure from the journals (or,
for journals that predate the exposure field, the camera's state at the start), and how far under the planner's
"full" the base sat, read from the capture's own RAWs.

  python -X faulthandler owner_headroom.py <archive tool> <out.json>

"Full" is the survey's rule (strehl survey, `base_s = t_long x TARGET / body_top`, TARGET 0.8): the shutter at which
the body's top (the largest colour's 99.9th percentile of subject sites, sites over twice the green 99.9th set aside
as highlights) reaches 0.8 of full scale. Read here from up to 6 member-1 base frames spread over each stack, each
restored from its archive into scratch, decoded with rawpy (visible image copied inside the context) and deleted.
Subject sites: level at least 0.02 of the range (the ground reads under it). Stops under full = log2(0.8 / top).
Also: the share of green subject sites at or over 0.98 of the range in those frames (what the base clipped).
Read only over D:\\StrehlCaptures.
"""
import collections
import datetime
import json
import math
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
import rawpy

tool, outp = sys.argv[1], sys.argv[2]
LIB = pathlib.Path(os.path.expandvars(r'%LOCALAPPDATA%\strehl\projects.json'))
ROOT = pathlib.Path('D:/StrehlCaptures')
TMP = pathlib.Path('C:/strehl-scratch/impl/review-expose/raw')
TMP.mkdir(parents=True, exist_ok=True)
ids = sorted(set('stack-%s-%s' % m for m in re.findall(r'stack-(\d{13})-(\d+)', LIB.read_text(encoding='utf-8'))))


def sh(c):
    n, d = c >> 16, c & 0xffff
    return n / d if d else float('nan')


rows = []
for s in ids:
    d = ROOT / s
    man = json.loads((d / 'manifest.json').read_text())
    if man.get('capture_kind') != 'plan':
        continue
    p = man.get('plan', {})
    ev = [json.loads(l) for l in (d / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
    tiers = collections.Counter()
    names = []
    fnum = collections.Counter()
    for e in ev:
        x = e['data']
        if e['event'] == 'capture_intent':
            ex = x.get('exposure') or {}
            if ex:
                tiers[(x.get('tier', 'base'), round(sh(ex['shutter']), 4), ex.get('iso'))] += 1
            fv = (((x.get('camera_status') or {}).get('properties') or {}).get('FNumber') or {}).get('value')
            if fv:
                fnum[fv / 100] += 1
        if e['event'] == 'capture_buffered' and x.get('tier', 'base') == 'base':
            for f in (x.get('files') or []) + ((x.get('response') or {}).get('files') or []):
                if f.get('member_index') == 1 and f.get('tier', 'base') == 'base':
                    names.append(f['name'])
    st = man['initial_status']['properties']
    start = (round(sh(st['ShutterSpeed']['value']), 4), st['IsoSensitivity']['value'])
    base = [k for k in tiers if k[0] == 'base']
    base_exp = (base[0][1], base[0][2]) if base else start
    rungs = sorted({(k[1], k[2]) for k in tiers if k[0] == 'highlight'})
    nrung = sum(v for k, v in tiers.items() if k[0] == 'highlight')
    names = sorted(set(names))
    if not names and not any(k[0] == 'highlight' for k in tiers) and not (p.get('highlight')):
        # older journals: groups of four in order, member 1 first (no highlight groups in these plans)
        allf = sorted(f.name[:-len('.straw')] for f in d.glob('frame-*.ARW.straw'))
        names = allf[::4]
    pick = [names[int(i)] for i in np.linspace(0, len(names) - 1, min(6, len(names)))] if names else []
    samples = {0: [], 1: [], 2: []}
    nsub = 0
    for name in pick:
        src = d / (name + '.straw')
        if not src.exists():
            continue
        out = TMP / name
        out.unlink(missing_ok=True)
        r = subprocess.run([tool, 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
        if r.returncode != 0:
            print(s, name, 'restore failed', r.stderr[:200], flush=True)
            continue
        with rawpy.imread(str(out)) as raw:
            img = raw.raw_image_visible.copy()
            cols = raw.raw_colors_visible.copy()
            black = float(np.mean(raw.black_level_per_channel))
            white = float(raw.white_level)
        out.unlink()
        lev = (img.astype(np.float32) - black) / (white - black)
        subj = lev >= 0.02
        nsub += int(subj.sum())
        for c, idv in ((0, [0]), (1, [1, 3]), (2, [2])):
            v = lev[subj & np.isin(cols, idv)]
            samples[c].append(v[::5])
    rec = dict(capture=s, when=datetime.datetime.fromtimestamp(int(s.split('-')[1]) / 1000).strftime('%Y-%m-%d %H:%M'),
               base_shutter_s=base_exp[0], base_iso=base_exp[1],
               base_from='journal' if base else 'camera state at the start (journal predates the exposure field)',
               f_number=sorted(fnum) or None, step=p.get('step'), planes=man.get('planned_planes'),
               rungs=[dict(shutter_s=r[0], iso=r[1]) for r in rungs], rung_groups=nrung,
               highlight_plan={k: v for k, v in (p.get('highlight') or {}).items() if k in ('every', 'react')},
               frames_read=len(pick))
    if all(len(v) for v in samples.values()):
        allv = {c: np.concatenate(v) for c, v in samples.items()}
        g999 = float(np.percentile(allv[1], 99.9))
        top = max(float(np.percentile(allv[c][allv[c] < 2 * g999], 99.9)) for c in range(3))
        rec.update(body_top=top, stops_under_full=math.log2(0.8 / top),
                   full_s_at_base_iso=base_exp[0] * 0.8 / top,
                   green_clipped_share=float((allv[1] >= 0.98).mean()),
                   green_p50=float(np.percentile(allv[1], 50)), green_p90=float(np.percentile(allv[1], 90)),
                   green_p99=float(np.percentile(allv[1], 99)), green_p999=float(np.percentile(allv[1], 99.9)),
                   # headroom of the bulk: the green 99th percentile against the survey's 0.8 (an upper bound on
                   # the body-top headroom, since the 99.9th sits higher)
                   stops_p99_under_08=math.log2(0.8 / max(float(np.percentile(allv[1], 99)), 1e-6)))
    rows.append(rec)
    print(json.dumps(rec), flush=True)
TMP.rmdir()
pathlib.Path(outp).write_text(json.dumps(rows, indent=1) + '\n')
