"""Review of lane closeup-cal, third pass: a slow receiver registry (records only, no RAW) for the client-thread
stall test. N finished `plan` runs of the owner's camera at ISO 100 whose journals are large (one `capture_buffered`
line a RAW plus filler `focus_complete` lines, the kind a long stack writes), receipts that pair.

    python -I slowreg.py FOLDER N JOURNAL_MB [nopair]

Writes FOLDER/runs/stack-<ms>-1/{manifest.json,result.json,events.jsonl,transfer-receipts.jsonl} and
FOLDER/receiver.runs.json. Every location must lie under C:\\strehl-scratch.
"""
import json
import os
import sys

folder, n, mb = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
nopair = len(sys.argv) > 4 and sys.argv[4] == 'nopair'  # receipts off by one byte: no run pairs, so every journal is read
assert os.path.realpath(folder).lower().startswith('c:\\strehl-scratch\\'), folder
runs = os.path.join(folder, 'runs')
os.makedirs(runs, exist_ok=True)
registry = {}
for i in range(n):
    name = 'stack-%d-1' % (1797000000000 + i * 1000)
    d = os.path.join(runs, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'manifest.json'), 'w') as f:
        json.dump({"capture_kind": "plan", "initial_status": {"model": "ILCE-7CR"}, "raw_format": "sony-uncompressed",
                   "plan": {"start": 1, "end": 2, "step": 1}}, f)
    with open(os.path.join(d, 'result.json'), 'w') as f:
        f.write('{}')
    raws = 960
    with open(os.path.join(d, 'transfer-receipts.jsonl'), 'w', newline='\n') as f:
        for k in range(raws):
            f.write(json.dumps({"logical_name": "frame-%06d.ARW" % (k + 1), "ok": True, "bytes": 125177856 + k + int(nopair),
                                "storage_bytes": 38000000 + k, "storage_encoding": "strehl-archive-v2"}) + '\n')
    filler = json.dumps({"event": "focus_complete", "data": {"pad": "x" * 900}}) + '\n'
    target = int(mb * 1024 * 1024)
    with open(os.path.join(d, 'events.jsonl'), 'w', newline='\n') as f:
        size = 0
        for g in range(raws // 4):
            line = json.dumps({"event": "capture_buffered", "data": {"exposure": {"iso": 100, "shutter": 1638410},
                               "response": {"camera_reply": {"files": [{"bytes": 125177856 + g * 4 + m}
                                                                       for m in range(4)]}}}}) + '\n'
            f.write(line)
            size += len(line)
        while size < target:
            f.write(filler)
            size += len(filler)
    registry[name] = {"folder": d, "compress_raw": True}
with open(os.path.join(folder, 'receiver.runs.json'), 'w') as f:
    json.dump(registry, f)
print('runs', n, 'journal MB', mb)
