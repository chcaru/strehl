"""Lane hold-picture: per render, the master's SHA-256 and exit code, the four-shot verdicts
(result.four-shot-groups.json), the engine's own report lines (four-shot groups, stillness, restoration, cutoffs,
alignment census, glint layer), and per group: verdict, reason and members' residuals.

  python summary.py <out.json>
"""
import collections
import json
import pathlib
import sys

OUT = pathlib.Path('C:/strehl-scratch/impl/hold-picture/out')
res = {}
for d in sorted(OUT.iterdir()):
    if not (d / 'sha256.txt').exists():
        continue
    sha = (d / 'sha256.txt').read_text().split()
    r = dict(master_sha256=sha[0], exit=int(sha[2]))
    lines = [ln.rstrip() for ln in (d / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines()
             if not ln.startswith('STREHL_UI_PROGRESS')]
    r['attempts'] = sum(1 for ln in lines if ln.startswith('attempt '))

    def last(prefix):
        v = [ln for ln in lines if ln.startswith(prefix)]
        return v[-1] if v else None
    r['four_shot_line'] = last('four-shot groups')
    r['stillness_line'] = last('stillness')
    r['restore_line'] = last('optical restore : ')
    r['cutoffs'] = [ln.strip()[:40] for ln in lines if ln.strip().startswith(('R: cutoff', 'G: cutoff', 'B: cutoff'))][-3:]
    r['census_line'] = last('alignment      : in-focus census, span 4')
    r['glint_line'] = last('glint layer     : 20 frames') or last('glint layer     : 10 frames')
    r['demoted'] = sorted(set(ln for ln in lines if ln.startswith('pixel shift     : frame')))
    g = d / 'result.four-shot-groups.json'
    if g.exists():
        j = json.loads(g.read_text())
        r['verdicts'] = dict(collections.Counter(x['verdict'] for x in j['groups']))
        r['groups'] = [dict(plane=x.get('plane'), target=x.get('target'), verdict=x['verdict'], reason=x.get('reason'),
                            residuals=[[round(v, 3) for v in m['residual']] for m in x.get('members', []) if m.get('residual')],
                            local_px=(x.get('witness') or {}).get('local_px'))
                       for x in j['groups']]
    res[d.name] = r
    print('%-7s %s exit %d attempts %d %s' % (d.name, r['master_sha256'][:16], r['exit'], r['attempts'], r.get('verdicts')))
    for k in ('four_shot_line', 'stillness_line', 'restore_line', 'census_line', 'glint_line'):
        print('   ', (r[k] or '-')[:230])
    print('    cutoffs', r['cutoffs'])
    for ln in r['demoted']:
        print('   ', ln[:230])
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + '\n')
