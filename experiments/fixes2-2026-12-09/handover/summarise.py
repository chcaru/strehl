"""Hand-over lane: one line per render of the batch (C:/strehl-scratch/sw/ho-render/out/<tag>): master and
photograph sha256, planes fused / left on the base, each refused plane's hand-over reading, the hand-over
medians of the fused planes (highlight-report.jsonl), the restoration, the fold trace's wall and the
render's wall.

  python summarise.py [tag ...]   (default: every tag in out/)
"""
import json
import pathlib
import re
import sys

OUT = pathlib.Path('C:/strehl-scratch/sw/ho-render/out')
tags = sys.argv[1:] or sorted(p.name for p in OUT.iterdir() if p.is_dir())
for tag in tags:
    d = OUT / tag
    log = (d / 'log.txt').read_text(encoding='utf-8', errors='replace')
    sha = (d / 'sha256.txt').read_text().split() if (d / 'sha256.txt').exists() else ['?', '?', '?']
    # the last fusion summary line is the main pass
    fused = re.findall(r'highlights      : (\d+) planes fused .*?, (\d+) the base exposure alone', log)
    refused = re.findall(r'the (\d+) hand-over sites read ([0-9.]+) after', log)
    rep = []
    if (d / 'highlight-report.jsonl').exists():
        seen = {}
        for line in open(d / 'highlight-report.jsonl', encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                # two render threads' lines can interleave in the report; skipped
                continue
            h = r.get('handover_median_spread_sites')
            if h and r.get('plane') is not None:
                seen[r['plane']] = h[0]
        rep = [seen[k] for k in sorted(seen)]
    restore = re.findall(r'STREHL_UI_PROGRESS event=optical-restore state=(\w+)[^\n]*?tiles=(\d+)', log)
    na = 'NOT APPLIED' in log
    fold = re.findall(r'fold trace      : ([0-9.]+) s of fold', log)
    wall = re.findall(r'wall ([0-9.]+) s exit (\d+)', log)
    print('== %s' % tag)
    print('   master %s | result %s' % (sha[0][:16], sha[2][:16] if len(sha) > 2 else '?'))
    print('   fused/base-alone per pass %s' % fused)
    print('   refused hand-overs %s' % sorted({float(v) for _, v in refused}))
    if rep:
        print('   fused planes hand-over %.4f-%.4f (n %d, median %.4f)' % (min(rep), max(rep), len(rep), sorted(rep)[len(rep) // 2]))
    print('   restoration %s%s' % (restore[-1] if restore else '-', ' NOT APPLIED' if na else ''))
    print('   fold trace %s s; wall %s' % (fold, wall[-1] if wall else '?'))
