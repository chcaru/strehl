"""A big made stack WITH short exposures, for the memory only: each plane's four shots stand in, as hard links, for its two short groups too."""
import json, os, shutil; from made import *
src, d = H / 'made/inside', H / 'made/bigshort'; shutil.rmtree(d, ignore_errors=True); (d / 'made').mkdir(parents=True)
E = [json.loads(l) for l in open(H / 'made/short/made/events.jsonl')]; base = [json.loads(l) for l in open(src / 'made/events.jsonl')]; n = 0; rec = []
for e in E:
    j = e['data']['response']['files'][0]['plane'] - 1
    for k, f in enumerate(e['data']['response']['files']): os.link(src / 'made' / (base[j]['data']['response']['files'][k]['name'] + '.straw'), d / 'made' / (f['name'] + '.straw')); n += 1
for f in ('events.jsonl', 'transfer-receipts.jsonl'): shutil.copy(H / 'made/short/made' / f, d / 'made' / f)
print(n, 'files')
t = open(src / 'map.txt').read(); s = open(H / 'made/short/map.txt').read(); D = lambda x: x.split('stack-digest ')[1].split()[0]; open(d / 'map.txt', 'w', newline='\n').write(t.replace(D(t), 'ae1b21d5c8d4c903'))
