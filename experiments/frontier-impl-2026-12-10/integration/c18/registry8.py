"""Candidate 18: build the eight-stack records-only registry (the one smooth18.py's ladder cell builds per run),
kept at one path for the second cut's reviewer to compare with.

  python -I registry8.py <folder>

<folder>/runs/<stack>/ gets copies (read only from the source) of each stack's manifest.json,
transfer-receipts.jsonl, events.jsonl and result.json; no RAW. <folder>/receiver.runs.json names each copy with
compress_raw true, as smooth18.standin() writes it. Prints each stack and its four files' sizes.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth18 as S  # noqa: E402

out = os.path.abspath(sys.argv[1])
if os.path.exists(out):
    raise SystemExit(f'{out} exists; choose a new folder')
reg = {}
for src in S.STACKS:
    run = os.path.join(out, 'runs', os.path.basename(src))
    os.makedirs(run)
    sizes = []
    for f in S.RECORDS:
        shutil.copyfile(os.path.join(src, f), os.path.join(run, f))
        sizes.append(os.path.getsize(os.path.join(run, f)))
    reg[os.path.basename(src)] = {"folder": run, "compress_raw": True}
    print(src, sizes)
with open(os.path.join(out, 'receiver.runs.json'), 'w') as f:
    json.dump(reg, f, indent=1)
