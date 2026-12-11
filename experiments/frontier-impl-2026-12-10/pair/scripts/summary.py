"""Lane pair: per render, the master's SHA-256, the four-shot verdicts (result.four-shot-groups.json) and the
optical restoration's line (log.txt).

  python summary.py <out.json>
"""
import collections
import json
import pathlib
import sys

OUT = pathlib.Path('C:/strehl-scratch/impl/pair/out')
res = {}
for d in sorted(OUT.iterdir()):
    if not (d / 'sha256.txt').exists():
        continue
    sha = (d / 'sha256.txt').read_text().split()
    r = dict(master_sha256=sha[0], exit=int(sha[2]))
    g = d / 'result.four-shot-groups.json'
    if g.exists():
        j = json.loads(g.read_text())
        r['verdicts'] = dict(collections.Counter(x['verdict'] for x in j['groups']))
    lines = [ln for ln in (d / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines()
             if not ln.startswith('STREHL_UI_PROGRESS')]
    rest = [ln.strip() for ln in lines if ln.startswith('optical restore : ON (default') or ln.startswith('optical restore : NOT')
            or ln.startswith('optical restore : OFF')]
    cut = [ln.strip()[:60] for ln in lines if ln.strip().startswith(('R: cutoff', 'G: cutoff', 'B: cutoff'))]
    r['restoration'] = rest[-1][:200] if rest else 'no line'
    r['cutoffs'] = cut
    res[d.name] = r
    print('%-8s %s exit %d %s | %s %s' % (d.name, r['master_sha256'][:16], r['exit'], r.get('verdicts'), r['restoration'][:70],
                                         ' '.join(c[:27] for c in cut)))
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + '\n')
