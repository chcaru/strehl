import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# again.py: the lines that the author did not run again: the three refusals of (d) on the real finish, the guard at 2.0, press .91
import json, pathlib, shutil, contextlib, io
W = r'C:\strehl-scratch\impl\wt\tb-review-finish'; B = pathlib.Path('G:/strehl-work/tb-review-finish')
sys.path.insert(0, W + r'\scripts'); sys.dont_write_bytecode = True
import bench; R = sys.modules['bench.remake']; root = B / 'mut2/again'
S = bench.stack('G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff')
def run(name, file=None, was=None, now=None, most=2.5):
    shutil.copytree(W + r'\finishes', root / name / 'finishes', dirs_exist_ok=True); R.ROOT, R.MOST = root / name, most
    if file:
        p = root / name / 'finishes/green-scarab-a2' / file; t = p.read_text('utf-8'); assert t.count(was) >= 1, (name, t.count(was)); p.write_text(t.replace(was, now, 1), 'utf-8', newline='\n')
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said): got = bench.remake('green-scarab-a2', on=S, out=str(B / 'out' / ('ag-' + name) / 'again.tif')); got = f'MADE, same {got.same}'
    except Exception as why: got = f'{type(why).__name__}: {str(why)[:260]}'
    print(name, '| rows', said.getvalue().count(' ...'), '|', got.replace('\n', ' '), '| said aloud:', [q.strip()[:70] for q in said.getvalue().splitlines() if 'NOT' in q][:3], flush=True)
run('mark', 'finish.toml', 'mark = "drawn"\n', '')
run('note', 'finish.toml', 'sha256 = "83008e04', 'sha256 = "00008e04')
run('unnamed', 'rim.py', 'import ', "import numpy as _n; _n.load(__import__('place').D + 'up3.npy', mmap_mode='r')\nimport ")
run('guard', most=2.0)
run('press', 'finals.py', 'press=.90', 'press=.91')
