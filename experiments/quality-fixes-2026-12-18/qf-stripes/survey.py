"""Every finished picture and every merge under it: cells, share, chance.   python survey.py            writes G:/strehl-work/qf-stripes/out/survey.json"""
from common import *
out = O / 'out/survey.json'
got = json.loads(out.read_text()) if out.is_file() else {}
for name, file in [(n, f[0]) for n, f in FINISHED.items()] + list(MERGES.items()):
    if name in got:                                             # take the file away to ask all again
        continue
    s = stripes(file)
    got[name] = {k: getattr(s, k) for k in ('count', 'looked', 'share', 'chance', 'middle', 'size', 'cells', 'places')}
    most = s.cells[0]['strength'] if s.cells else 0
    print(f'{name:26} cells {s.count:6} of {s.looked:7} = {s.share:.3%}, chance {s.chance:5}, places {len(s.places):5}, strength {s.middle:.1f}, most {most:.1f} | {s.places[:3]}', flush=True)
    out.write_text(json.dumps(got))
