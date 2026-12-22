"""Can the engine use the survey's 1/25 s single shots as highlight frames? A small arm to ask it: planes 112 to 127
(16 single shots at 1.3 s) with the 1/25 s single shot of every even plane recorded after it as a highlight group
(tier "highlight", one member), the way a planned capture records its four-shot highlight groups.
python -I tierarm.py <out dir>"""
import copy, json, pathlib, shutil, sys
src = pathlib.Path('C:/strehl-scratch/impl/qf-closeupfinish/capture/glitter-weevil-close-up')
S = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night11/calibration/A5-survey-stack-1797590217326-115392')
out = pathlib.Path(sys.argv[1]); assert 'qf-closeupfinish' in str(out); out.mkdir()
ev = [json.loads(l) for l in open(src / 'events.jsonl', encoding='utf-8')][112:128]
short = {}
for l in open(S / 'events.jsonl', encoding='utf-8'):
    e = json.loads(l)
    if e['event'] == 'capture_buffered' and e['data']['exposure']['shutter'] == 65561:
        short[e['data']['target']] = e
E, R, n = [], [], 0
for i, b in enumerate(ev):
    for e, d, tier in [(b, src, 'base')] + ([(short[b['data']['target']], S, 'highlight')] if i % 2 == 0 else []):
        e = copy.deepcopy(e); f = e['data']['response']['files'][0]; n += 1
        name = 'frame-%06d.ARW' % n
        shutil.copyfile(d / (f['name'] + '.straw'), out / (name + '.straw'))
        f['name'] = name; f['plane'] = i + 1; f['tier'] = tier; e['data']['ordinal'] = i; e['data']['tier'] = tier
        E.append(e); R.append({'durable': True, 'ok': True, 'logical_name': name, 'sha256': f['sha256']})
m = json.load(open(src / 'manifest.json', encoding='utf-8'))
m['plan']['highlight'] = {'every': 2, 'first_plane': 1, 'last_plane': 16, 'react': True, 'shorter': 65561, 'shots': 1, 'shutter': 65561}
t = [e['data']['target'] for e in ev]
m['plan'].update(start=t[0], end=t[-1]); m['focus_positions'] = t; m['planned_planes'] = 16; m['planned_raws'] = n
json.dump(m, open(out / 'manifest.json', 'w'), indent=1)
open(out / 'events.jsonl', 'w', newline='\n').writelines(json.dumps(e) + '\n' for e in E)
open(out / 'transfer-receipts.jsonl', 'w', newline='\n').writelines(json.dumps(r) + '\n' for r in R)
print(n, 'frames')
