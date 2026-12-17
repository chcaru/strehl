"""Lane rig, day 10: a stack's stored bytes per RAW by exposure. The capture journal's `capture_buffered` lines give,
in order, each group's exposure and its files' original sizes; the transfer receipts give, in order, each RAW's
original and stored size. They are paired in order and checked by original size (the pairing the closeup-cal lane
uses; two neighbouring groups of equal sizes could swap, which moves the figures by their difference only).

    python d10byexp.py FOLDER...
"""
import collections
import json
import pathlib
import statistics
import sys

for f in sys.argv[1:]:
    folder = pathlib.Path(f)
    groups = []
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get('event') != 'capture_buffered':
            continue
        d = e.get('data') or {}
        sh = (d.get('exposure') or {}).get('shutter')
        files = ((d.get('response') or {}).get('camera_reply') or {}).get('files') or []
        for x in files:
            groups.append((sh, x.get('bytes')))
    rec = []
    for line in open(folder / 'transfer-receipts.jsonl', encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            if str(r.get('logical_name', '')).startswith('frame-'):
                rec.append((r.get('bytes'), r.get('storage_bytes')))
    rec.sort(key=lambda x: 0)
    by = collections.defaultdict(list)
    mismatched = 0
    for (sh, ob), (rb, sb) in zip(groups, rec):
        if ob != rb:
            mismatched += 1
        by[sh].append(sb)
    print(json.dumps({'folder': folder.name, 'raws_journal': len(groups), 'raws_receipts': len(rec),
                      'original_size_mismatches': mismatched,
                      'by_shutter_code': {str(k): {'raws': len(v), 'mean_stored_mb': round(statistics.mean(v) / 1e6, 2)}
                                          for k, v in sorted(by.items(), key=lambda kv: -(kv[0] or 0))}}))
