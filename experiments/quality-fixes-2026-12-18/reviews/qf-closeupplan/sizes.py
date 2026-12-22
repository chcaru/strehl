"""Read-only: RAW bytes by exposure tier from one capture's journal and receipts, and what they ask of the disk.

    python -I sizes.py <capture folder>
"""
import collections
import json
import pathlib
import shutil
import sys

d = pathlib.Path(sys.argv[1])
raw, stored = {}, {}
for line in (d / 'transfer-receipts.jsonl').read_text(encoding='utf-8').splitlines():
    x = json.loads(line)
    n = x.get('logical_name', '')
    if n.endswith('.ARW'):
        raw[n] = x.get('storage_bytes') or x['bytes']
        stored[n] = x.get('storage_bytes') or x['bytes']
        camera = x['bytes']
groups = []
for line in (d / 'events.jsonl').read_text(encoding='utf-8').splitlines():
    e = json.loads(line)
    if e['event'] == 'capture_buffered':
        groups.append([f['name'] for f in e['data']['response']['files'] if f['name'] in raw])
tiers = collections.defaultdict(list)
for g in groups:
    m = sum(raw[n] for n in g) / len(g)
    tiers['over 40 MB' if m > 40e6 else '30 to 40 MB' if m > 30e6 else 'under 30 MB'] += g
print('as the camera wrote it', camera / 1e6, 'MB')
print(len(raw), 'RAWs, largest stored', max(raw.values()) / 1e6, 'MB')
means = 0
for k, v in tiers.items():
    s = sum(stored[n] for n in v) / len(v) / 1e6
    print(f'  {k}: {len(v)} RAWs, mean {sum(raw[n] for n in v) / len(v) / 1e6:.2f} MB, stored {s:.2f} MB')
    means += 4 * s / 1000
print(f'a plane with every tier: {means:.3f} GB')
big = max(raw.values())
for planes in (187, 210):
    ask = planes * 12 * (1.15 * big + 65536) + 512 * 2**20
    print(f'  {planes} planes: writes {planes * means:.0f} GB, Start asks at least {ask / 1e9:.0f} GB')
for v in ('C:/', 'D:/'):
    print(v, f'{shutil.disk_usage(v).free / 1e9:.1f} GB free')
