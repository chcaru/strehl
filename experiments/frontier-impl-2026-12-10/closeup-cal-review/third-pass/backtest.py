"""Review of lane closeup-cal, third pass: backtest main's expected-size rule (switch off) against round 3's rule
(switch on) over run folders, written from the two rules' descriptions in the code, not from the lane's scripts.
READ ONLY over every run folder: it opens manifest.json, result.json (existence), events.jsonl and
transfer-receipts.jsonl, and writes only OUT.

    python -I backtest.py OUT.json NAME=FOLDER_OF_RUN_FOLDERS_OR_REGISTRY_JSON ...

Each run folder is placed in time by the unix ms in its name (stack-<ms>-<pid>). A target is a finished `plan`
stack whose RAWs pair with its journal; it is planned as it was shot (its own RAW count at each shutter, its base
the longest shutter) and priced from the runs that existed before it:

- off (main 740ddf815, `expected_per_raw` x planes x shots): the newest earlier run of the same camera model with at
  least 4 ok RAW receipts, of any kind; its mean stored bytes per RAW (format 1 scaled by 0.96 when the target is
  format 2; an unknown encoding at the mean original size) times the target's base RAWs only.
- on (acd54dfe8, `expected_stack_bytes`): the newest earlier size sample of the same model at the target's ISO
  (finished `plan` stack, >= 8 RAWs, one ISO, receipts that pair); base RAWs at its base mean, each rung at its mean
  the same stops below its base (linear between, held at its ends), and past its darkest + 0.5 stop at the darkest
  x 1.05. No sample: no figure. The host bound clamp is not applied (the bound of the time is not recorded).
"""
import json
import math
import os
import re
import sys

out = sys.argv[1]


def secs(code):
    if code is None:
        return None
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else None


def read_run(folder):
    try:
        with open(os.path.join(folder, 'manifest.json'), encoding='utf-8') as f:
            m = json.load(f)
    except (OSError, ValueError):
        return None
    name = os.path.basename(folder.rstrip('\\/'))
    t = re.match(r'stack-(\d{13})-', name)
    rec = []
    try:
        with open(os.path.join(folder, 'transfer-receipts.jsonl'), encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if str(r.get('logical_name', '')).endswith('.ARW') and r.get('ok') is True \
                        and r.get('bytes') is not None and r.get('storage_bytes') is not None:
                    rec.append((r['logical_name'], r['bytes'], r['storage_bytes'],
                                r.get('storage_encoding') or 'identity'))
    except OSError:
        return None
    jr = []
    try:
        with open(os.path.join(folder, 'events.jsonl'), encoding='utf-8') as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get('event') != 'capture_buffered':
                    continue
                d = e.get('data') or {}
                ex = d.get('exposure') or {}
                for fl in ((d.get('response') or {}).get('camera_reply') or {}).get('files') or []:
                    if 'bytes' in fl:
                        jr.append((ex.get('iso'), ex.get('shutter'), fl['bytes']))
    except OSError:
        pass
    rec.sort()
    paired = len(rec) == len(jr) and len(rec) > 0 and all(r[1] == j[2] for r, j in zip(rec, jr))
    isos = sorted({j[0] for j in jr}, key=str)
    by = {}
    if paired:
        for r, j in zip(rec, jr):
            by.setdefault(j[1], []).append(r[2])
    return dict(name=name, folder=folder, t=int(t.group(1)) if t else None, kind=m.get('capture_kind'),
                model=(m.get('initial_status') or {}).get('model'), raw_format=m.get('raw_format'),
                finished=os.path.isfile(os.path.join(folder, 'result.json')), raws=len(rec),
                stored=sum(r[2] for r in rec), mean=(sum(r[2] for r in rec) // len(rec)) if rec else None,
                original=(sum(r[1] for r in rec) // len(rec)) if rec else None,
                encoding=rec[-1][3] if rec else None, paired=paired, isos=isos,
                by={k: (len(v), sum(v) / len(v)) for k, v in by.items() if k is not None})


def sample(r):
    return (r['finished'] and r['kind'] == 'plan' and r['raws'] >= 8 and r['paired']
            and len(r['isos']) == 1 and r['isos'][0] is not None and r['by'])


def points(by):
    base = max(secs(k) for k in by)
    return sorted((math.log2(base / secs(k)), v[1]) for k, v in by.items())


def at_stops(pts, below):
    if below <= pts[0][0]:
        return pts[0][1]
    if below >= pts[-1][0]:
        return pts[-1][1]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= below <= d1:
            return v0 + (v1 - v0) * (below - d0) / (d1 - d0) if d1 > d0 else v0


def price_on(src, tgt):
    pts = points(src['by'])
    darkest = pts[-1][0]
    base = max(secs(k) for k in tgt['by'])
    scale = 0.96 if (src['encoding'] == 'strehl-archive-v1' and tgt['encoding'] == 'strehl-archive-v2') else 1.0
    total = 0.0
    for k, (n, _) in tgt['by'].items():
        below = max(0.0, math.log2(base / secs(k)))
        v = at_stops(pts, below)
        if below > darkest + 0.5:
            v *= 1.05
        total += v * scale * n
    return total


def price_off(src, tgt):
    base_code = max(tgt['by'], key=secs)
    n_base = tgt['by'][base_code][0]
    enc = src['encoding']
    if enc == 'strehl-archive-v2':
        per = src['mean']
    elif enc == 'strehl-archive-v1':
        per = src['mean'] * (0.96 if tgt['encoding'] == 'strehl-archive-v2' else 1.0)
    else:
        per = src['original']
    return per * n_base


def folders_of(spec):
    if spec.lower().endswith('.json'):
        with open(spec, encoding='utf-8') as f:
            reg = json.load(f)
        out_ = []
        for v in reg.values():
            p = v if isinstance(v, str) else v.get('folder', '')
            p = p[4:] if p.startswith('\\\\?\\') else p
            if os.path.isdir(p):
                out_.append(p)
        return out_
    if os.path.isfile(os.path.join(spec, 'manifest.json')):
        return [spec]
    return [os.path.join(spec, n) for n in os.listdir(spec) if os.path.isdir(os.path.join(spec, n))]


result = {}
for arg in sys.argv[2:]:
    label, specs = arg.split('=', 1)
    seen, runs = set(), []
    for spec in specs.split(';'):
        for f in folders_of(spec):
            key = os.path.basename(f.rstrip('\\/'))
            if key in seen:
                continue
            seen.add(key)
            r = read_run(f)
            if r and r['t']:
                runs.append(r)
    runs.sort(key=lambda r: r['t'])
    rows = []
    for i, tgt in enumerate(runs):
        if not sample(tgt) or tgt['isos'] != [100] and label.startswith('owner'):
            continue
        before = runs[:i]
        off_src = next((r for r in reversed(before) if r['model'] == tgt['model'] and r['raws'] >= 4), None)
        on_src = next((r for r in reversed(before) if r['model'] == tgt['model'] and sample(r)
                       and r['isos'] == tgt['isos']), None)
        row = dict(target=tgt['name'], iso=tgt['isos'][0], raws=tgt['raws'], stored_gb=round(tgt['stored'] / 1e9, 3),
                   shutters={str(k): [v[0], round(v[1] / 1e6, 1)] for k, v in tgt['by'].items()})
        for rule, src, fn in (('off', off_src, price_off), ('on', on_src, price_on)):
            if src is None:
                row[rule] = None
                continue
            e = fn(src, tgt)
            row[rule] = dict(source=src['name'], kind=src['kind'], iso=src['isos'], gb=round(e / 1e9, 3),
                             ratio=round(e / tgt['stored'], 3))
        rows.append(row)
    def summary(rule):
        rs = [r[rule]['ratio'] for r in rows if r[rule]]
        if not rs:
            return dict(n=0, no_figure=len(rows))
        s = sorted(rs)
        err = sorted(abs(x - 1) for x in rs)
        return dict(n=len(rs), no_figure=len(rows) - len(rs), median_ratio=s[len(s) // 2], min=s[0], max=s[-1],
                    median_abs_err=round(err[len(err) // 2], 3), within_10pct=sum(e <= 0.10 for e in err),
                    within_25pct=sum(e <= 0.25 for e in err), worst=round(err[-1], 3))
    result[label] = dict(runs=len(runs), targets=rows, off=summary('off'), on=summary('on'))
    print('==', label, 'runs', len(runs), 'targets', len(rows))
    for r in rows:
        f = lambda x: ('%s %.3f (%s)' % (x['gb'], x['ratio'], x['kind'])) if x else 'no figure'
        print('  %-28s iso %-4s stored %7.3f GB | off %-32s | on %s' % (r['target'], r['iso'], r['stored_gb'],
                                                                         f(r['off']), f(r['on'])))
    print('  off', result[label]['off'])
    print('  on ', result[label]['on'])
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(result, indent=1) + '\n')
