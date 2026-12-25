"""My own folds of my copy of the scarab, one at a time under the PC's lock.  python myfold.py <main|p3>:<name>:<card|processor|both>[:NAME=VALUE,...][:more arguments]"""
import sys, json, pathlib, hashlib, shutil
from bench import render
H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); X = dict(s3='G:/strehl-work/qf-pitfit/bin/strehl-s3.exe', s2='G:/strehl-work/qf-pitfit/bin/strehl-s2.exe', main='G:/strehl-work/tb-build-p1/bin/strehl-merged.exe', p3='G:/strehl-work/qf-pitfit/bin/strehl-p3.exe')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for job in sys.argv[1:]:
    who, name, on, sets, more, *_ = job.split('|') + ['', '']; at = H / 'store/scarab'; out = H / 'folds' / f'{who}-{name}'; shutil.rmtree(out, ignore_errors=True)
    line = [X[who], 'window', str(at), '--on', on, '--out', str(out), '--filled-by', json.load(open(at / 'window.json'))['build'], *[q for s in sets.split(',') if s for q in ('--set', s)], *more.split()]
    seen = render.run(out.name, render.START_GB, line, env={k: str(H / v) for k, v in (('LOCALAPPDATA', 'local'), ('TEMP', 'tmp'), ('TMP', 'tmp'), ('STREHL_CACHE_DIR', 'cache'))})
    print(name, who, sha(pathlib.Path(X[who]))[:8], 'exit', seen['exit'], 'peak GB', seen['peak_private_gb'], {f.name: sha(f)[:16] for f in sorted(out.glob('*.f32')) if 'chosen' not in f.name}, flush=True)
    if seen['exit']: print('   ', (H / 'log' / (out.name + '.log')).read_text('utf-8', 'replace').strip().splitlines()[-3:])
