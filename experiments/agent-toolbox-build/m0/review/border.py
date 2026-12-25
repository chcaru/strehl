"""The lane's first trap: a border that is black up to the picture's edge. Does the engine refuse every group, and does it say so?
Run: python border.py <scripts folder> <scratch>"""
import json, os, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
work = pathlib.Path(sys.argv[2])
import bench
made = sys.modules['bench.made']
for lit in (4, 2, 1, 0):
    made.LIT = lit
    m = bench.made_stack(work / f'lit{lit}')
    out = work / f'out{lit}'; out.mkdir(exist_ok=True)
    d = subprocess.run([os.environ['BENCH_PROGRAM'], 'stack', str(m.stack), '--merge', 'pyramid', '--srgb', '--out', str(out / 'photo.tiff'),
                        '--linear-master', str(out / 'master.tiff')], env=bench._environment(out, bench.RENDER | bench.PACE), capture_output=True)
    said = (d.stdout + d.stderr).decode('utf-8', 'replace')
    (out / 'log.txt').write_text(said, encoding='utf-8')
    g = json.loads((out / 'photo.four-shot-groups.json').read_text())
    print('LIT', lit, 'rc', d.returncode, 'record keys', list(g)[:12])
    print('   ', [l.strip()[:230] for l in said.splitlines() if 'refus' in l.lower() or 'WARN' in l or 'demot' in l.lower() or 'disagree' in l][:12])
