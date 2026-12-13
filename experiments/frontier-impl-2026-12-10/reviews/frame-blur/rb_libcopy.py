"""Review of lane frame-blur, seventh pass: a library copy as the desktop keeps it (capture_checks::keep), built
from a checker's journal: the last `stack_smear` record in it, keyed by the capture folder's name.

  python rb_libcopy.py <checker cache> <capture folder> <out capture-checks.json>
"""
import json
import pathlib
import sys
import time

cache, run, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
journals = sorted((cache / 'follow').glob('*.jsonl'))
rec = None
for j in journals:
    for l in open(j, encoding='utf-8'):
        if l.strip():
            v = json.loads(l)
            if 'stack_smear' in v:
                rec = v['stack_smear']
assert rec is not None, 'no record in the journal'
rec = dict(rec, kept_unix_ms=int(time.time() * 1000))
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({run.name: rec}))
print(json.dumps(dict(key=run.name, words=rec.get('words'), planes=len(rec.get('planes', [])))))
