"""Lane rig, day 10 (A6b): what a stack stores, from its transfer receipts, beside the plan's expected size.

    python d10size.py FOLDER [EXPECTED_GB]

Sums `storage_bytes` of every RAW receipt (`frame-*`), and of every receipt; per-RAW stored sizes are written to
<FOLDER name>-sizes.tsv in the scratch folder (name, original bytes, stored bytes). With EXPECTED_GB the error
(expected / stored - 1) is printed for the RAWs and for all files.
"""
import json
import pathlib
import sys

import nl

folder = pathlib.Path(sys.argv[1])
exp = float(sys.argv[2]) if len(sys.argv) > 2 else None
raws, total = [], 0
for line in open(folder / 'transfer-receipts.jsonl', encoding='utf-8'):
    if not line.strip():
        continue
    r = json.loads(line)
    sb = r.get('storage_bytes') or r.get('bytes') or 0
    total += sb
    if str(r.get('logical_name', '')).startswith('frame-'):
        raws.append((r['logical_name'], r.get('bytes'), sb))
tsv = nl.SCR / (folder.name + '-sizes.tsv')
tsv.write_text('name\toriginal_bytes\tstored_bytes\n' + ''.join('%s\t%s\t%s\n' % x for x in raws))
gb_raw = sum(x[2] for x in raws) / 1e9
res = {'folder': folder.name, 'raws': len(raws), 'stored_raw_gb': round(gb_raw, 4), 'stored_all_gb': round(total / 1e9, 4),
       'mean_raw_mb': round(gb_raw * 1e3 / max(1, len(raws)), 2), 'sizes': str(tsv)}
if exp:
    res['expected_gb'] = exp
    res['error_raw'] = round(exp / gb_raw - 1, 4)
    res['error_all'] = round(exp / (total / 1e9) - 1, 4)
print(json.dumps(res))
