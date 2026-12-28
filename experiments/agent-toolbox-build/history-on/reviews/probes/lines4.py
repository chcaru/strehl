import json, pathlib
D = sorted(pathlib.Path('G:/strehl-work/tb-review-history-on/tmp').glob('cli-*'))[-1]
def rd(k): return [{a: b for a, b in json.loads(l).items() if a not in ('at', 'check', 'prev')} for l in (D / f'm-{k}/result.strehl-history.jsonl').read_text('utf-8').splitlines() if l.strip()]
a, b = rd('main'), rd('head'); print(len(a), len(b))
for x, y in zip(a, b):
    for k in x.keys() | y.keys():
        if x.get(k) != y.get(k): print(x['n'], k, str(x.get(k))[:300], '|', str(y.get(k))[:300])
