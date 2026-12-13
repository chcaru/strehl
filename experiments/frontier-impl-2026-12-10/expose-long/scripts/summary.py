"""Lane expose-long: per render, the master's SHA-256 and exit, the four-shot groups' summary, the restoration's
decision and where its cutoff came from, its designed rise, and the largest per-frame clipped share the log reports.

  python summary.py <out.json>
"""
import json
import pathlib
import re
import sys

OUT = pathlib.Path('C:/strehl-scratch/impl/expose-long/out')
res = {}
for d in sorted(OUT.iterdir()):
    if not (d / 'sha256.txt').exists():
        continue
    sha = (d / 'sha256.txt').read_text().split()
    r = dict(master_sha256=sha[0], exit=int(sha[2]))
    lines = [ln for ln in (d / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines()
             if not ln.startswith('STREHL_UI_PROGRESS')]
    fs = [ln.split(':', 1)[1].strip() for ln in lines if ln.startswith('four-shot groups:')]
    r['four_shot'] = fs[-1] if fs else None
    st = [ln.strip() for ln in lines if ln.startswith(('optical restore : ON (default', 'optical restore : NOT',
                                                       'optical restore : OFF', 'optical restore : off'))]
    r['restoration'] = st[-1][:240] if st else 'no line'
    src = [ln.strip() for ln in lines if 'cutoffs R/G/B' in ln]
    r['cutoff_source'] = src[-1][:420] if src else None
    rise = [ln.strip() for ln in lines if ln.startswith('detail          :')]
    r['detail'] = rise[-1][:240] if rise else None
    clip = [float(m.group(1)) for ln in lines for m in [re.search(r'([0-9.]+) % of sites clipped', ln)] if m]
    r['clipped_pct_max'] = max(clip) if clip else None
    r['clipped_pct_mean'] = sum(clip) / len(clip) if clip else None
    wall = [ln for ln in lines if ln.startswith('exit ')]
    r['wall'] = wall[-1] if wall else None
    res[d.name] = r
    print('%-9s %s exit %d | %s' % (d.name, r['master_sha256'][:16], r['exit'], (r['four_shot'] or '')[:90]))
    print('          %s' % r['restoration'][:150])
    if r['cutoff_source']:
        print('          %s' % r['cutoff_source'][:200])
    print('          clipped max %s %% mean %s %%; %s' % (r['clipped_pct_max'], r['clipped_pct_mean'], r['wall']))
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + '\n')
