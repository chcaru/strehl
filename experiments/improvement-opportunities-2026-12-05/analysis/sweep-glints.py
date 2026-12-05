"""Glint tracks for the short-exposure focus sweeps taken on the rig (fsweep-*).

  python sweep-glints.py <series.jsonl> <scratch folder> <label> [K]

Runs stack-index.py, glint-cache.py (tier base), glint-track.py and glint-remeasure.py on the
sweep's folder, then deletes the cube. Outputs <scratch>/<label>/glints.npz and glints-rg.npz.
"""
import json
import pathlib
import shutil
import subprocess
import sys

here = pathlib.Path(__file__).parent
series = [json.loads(line) for line in open(sys.argv[1])]
scratch = pathlib.Path(sys.argv[2])
label = sys.argv[3]
K = sys.argv[4] if len(sys.argv) > 4 else '12'
rec = next(r for r in series if r.get('label') == label)
out = scratch / label
out.mkdir(parents=True, exist_ok=True)


def run(*args):
    print('+', *args, flush=True)
    subprocess.run([sys.executable, *map(str, args)], check=True, cwd=here)


run('stack-index.py', rec['folder'], out / 'index.json')
run('glint-cache.py', rec['folder'], out / 'index.json', out / 'cube', 1, 'base')
run('glint-track.py', out / 'cube', out / 'glints.npz', K, 1500)
run('glint-remeasure.py', out / 'cube', out / 'glints.npz', out / 'glints-rg.npz')
shutil.copy(out / 'cube' / 'meta.json', out / 'meta.json')
shutil.rmtree(out / 'cube')
print('done', label)
