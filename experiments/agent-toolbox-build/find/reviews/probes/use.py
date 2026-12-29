import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0); sys.path.insert(0, sys.argv[1] + '/scripts')
import contextlib, io, os, pathlib, shutil
s = pathlib.Path('G:/strehl-work/tb-review-find2/usestore'); shutil.rmtree(s, ignore_errors=True); s.mkdir(); os.environ['BENCH_STORE'] = str(s); os.environ.pop('BENCH_ASKED_LOG', None)
import bench
from bench import gathered as G
for q in open('G:/strehl-work/tb-review-find2/scratch/use20.txt', encoding='utf-8').read().splitlines():
    with contextlib.redirect_stdout(io.StringIO()): bench.help(q)
print((s / 'asked-questions.txt').read_text(encoding='utf-8'))
before = {p: p.read_bytes() for p in pathlib.Path(sys.argv[1], 'scripts').rglob('*.txt')}
G.main([str(s)]); assert before == {p: p.read_bytes() for p in before}; print('no .txt of the tree changed')
