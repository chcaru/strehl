"""Review of lane closeup-cal, gap (b): stored sizes by shutter, recomputed independently, and every
source -> target prediction of the expected size (READ ONLY over the run folders; writes only OUT).

    python -I sizes.py OUT.json FOLDER...

Per run: receipts (`transfer-receipts.jsonl`, ok ARW lines) paired with the journal's `capture_buffered`
files. Pairing is checked three ways: by original bytes in order (the product's check), by name order against
journal order, and by the camera file sizes' distinctness (how weak the bytes check is). Stored sizes are also
read from the `.straw` files on disk and compared with the receipts.

The prediction is written here from the lane's description, not from its code: each target RAW priced at the
source's mean stored size for its number of stops below the target's longest shutter, the source's sizes placed
at stops below the source's longest shutter, linear in between, held at the first and last.
"""
import collections
import json
import math
import os
import sys

out, folders = sys.argv[1], sys.argv[2:]


def seconds(code):
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else None


def read_run(folder):
    receipts = []
    with open(os.path.join(folder, 'transfer-receipts.jsonl'), encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if str(r.get('logical_name', '')).endswith('.ARW') and r.get('ok') is True:
                receipts.append((r['logical_name'], r['bytes'], r['storage_bytes'], r.get('storage_encoding')))
    journal = []
    with open(os.path.join(folder, 'events.jsonl'), encoding='utf-8') as f:
        for line in f:
            e = json.loads(line)
            if e.get('event') != 'capture_buffered':
                continue
            d = e['data']
            sh = d['exposure']['shutter']
            for fl in d['response']['camera_reply'].get('files') or []:
                if 'bytes' in fl:
                    journal.append((sh, fl['bytes']))
    return receipts, journal


runs = {}
for folder in folders:
    name = os.path.basename(folder.rstrip('\\/'))
    receipts, journal = read_run(folder)
    by_name = sorted(receipts)
    in_file_order = [r[0] for r in receipts] == [r[0] for r in by_name]
    paired = len(by_name) == len(journal) and all(r[1] == j[1] for r, j in zip(by_name, journal))
    # How weak is the bytes check: distinct original sizes, and would a shift of one group (4 RAWs) pass?
    originals = collections.Counter(j[1] for j in journal)
    shift4 = len(journal) > 4 and all(by_name[i + 4][1] == journal[i][1] for i in range(len(journal) - 4))
    swaps = 0
    for i in range(0, len(journal) - 8, 4):  # swap two neighbouring groups: caught?
        a = [j[1] for j in journal[i:i + 8]]
        b = a[4:] + a[:4]
        swaps += a == b
    disk = {}
    for r in by_name:
        p = os.path.join(folder, r[0] + '.straw')
        disk[r[0]] = os.path.getsize(p) if os.path.exists(p) else None
    disk_match = sum(1 for r in by_name if disk[r[0]] == r[2])
    sizes = collections.defaultdict(list)
    for r, j in zip(by_name, journal):
        sizes[j[0]].append(r[2])
    by_shutter = {sh: dict(raws=len(v), mean=sum(v) // len(v), seconds=seconds(sh)) for sh, v in sizes.items()}
    runs[name] = dict(
        raws=len(by_name), stored=sum(r[2] for r in by_name), encodings=sorted({r[3] for r in by_name}),
        receipts_already_in_name_order=in_file_order, paired_by_bytes_in_order=paired,
        distinct_original_sizes=len(originals), shift_by_one_group_passes_bytes_check=shift4,
        neighbouring_group_swaps_passing=swaps, straw_files_matching_receipt=disk_match,
        by_shutter={str(k): v for k, v in sorted(by_shutter.items(), key=lambda kv: -kv[1]['seconds'])})


def priced(src, below):
    pts = sorted(((math.log2(src['longest'] / v['seconds']), v['mean']) for v in src['by'].values()))
    if below <= pts[0][0]:
        return pts[0][1]
    if below >= pts[-1][0]:
        return pts[-1][1]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= below <= d1:
            return v0 + (v1 - v0) * (below - d0) / (d1 - d0) if d1 > d0 else v0


table = []
for s_name, s in runs.items():
    src = dict(by=s['by_shutter'], longest=max(v['seconds'] for v in s['by_shutter'].values()))
    for t_name, t in runs.items():
        base = max(v['seconds'] for v in t['by_shutter'].values())
        pred = sum(priced(src, math.log2(base / v['seconds'])) * v['raws'] for v in t['by_shutter'].values())
        mean_all = s['stored'] / s['raws'] * t['raws']
        table.append(dict(source=s_name, target=t_name, stored=t['stored'], by_kind=round(pred),
                          by_kind_ratio=round(pred / t['stored'], 4), mean_all_ratio=round(mean_all / t['stored'], 4)))

res = dict(runs=runs, predictions=table)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(res, indent=1) + '\n')
for n, r in runs.items():
    print(n, {k: v for k, v in r.items() if k != 'by_shutter'})
    for sh, v in r['by_shutter'].items():
        print('   ', sh, v)
for row in table:
    if row['source'] != row['target']:
        print(row['source'][-19:], '->', row['target'][-19:], row['by_kind_ratio'], 'mean of all', row['mean_all_ratio'])
