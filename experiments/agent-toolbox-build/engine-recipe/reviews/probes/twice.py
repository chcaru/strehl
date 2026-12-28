"""An old program asked twice under the switch, --set to an old program, fills on a drawn stack: python -B twice.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, shutil, hashlib, numpy as np
G = pathlib.Path('G:/strehl-work/tb-review-engine-recipe'); T = 'C:/strehl-scratch/impl/wt/tb-review-engine-recipe'
MAIN, MINE = 'G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe', str(G/'bin/strehl-c8fe5f8d3.exe'); st = G/'store-t'; shutil.rmtree(st, ignore_errors=True); st.mkdir()
os.environ.update(BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='tb-review-engine-recipe', BENCH_HOME=str(G/'home'), BENCH_STORE=str(st), BENCH_PROGRAM=MINE)
sys.path.insert(0, T + '/scripts'); import bench
from bench import render
m = bench.made_stack(); at = m.places['pit']; K = json.loads(open('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json').read())
f = st/'given.json'; f.write_text(json.dumps(K | {'key': None, 'files': render.identity(m.stack)})); S = {'STREHL_RESTORE_FROM': str(f)}
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:12]
def ask(what, do):
    print('==', what, flush=True)
    try: r = do(); print('   MADE', type(r).__name__, flush=True); return r
    except Exception as e: print('   REFUSED', type(e).__name__, ' '.join(str(e).split())[-330:], flush=True)
win = lambda exe, s=None: bench.window(m.stack, at=at, size=200, store=st, program=exe, switches=s)
w = ask('new, no switch', lambda: win(MINE)); w0 = ask('old, no switch', lambda: win(MAIN))
if w and w0: print('   light', sha(w.whole), sha(w0.whole))
ask('old under the switch, first', lambda: win(MAIN, S)); r = ask('old under the switch, AGAIN', lambda: win(MAIN, S))
n = ask('new under the switch', lambda: win(MINE, S)); n2 = ask('new under the switch, again', lambda: win(MINE, S))
if n: print('   light', sha(n.whole), 'finish of the plain window with the file', sha(bench.finish(w, S).light), 'plain', sha(bench.finish(w).light))
f2 = json.loads(f.read_text()); ks = f2['restoration']['Kernels']; ks[0], ks[2] = ks[2], ks[0]; f.write_text(json.dumps(f2))
q = ask('new under the switch, other content under that name', lambda: win(MINE, S))
if q and n: print('   the same light as before the change:', sha(q.whole) == sha(n.whole))
ask('old, finish --set', lambda: bench.finish(w0, S, filled_by=None)); ask('old by render.run, window --finish --set', lambda: render.run('old-set', 14, [MAIN, 'window', w0.folder, '--finish', '--set', f'STREHL_RESTORE_FROM={f}', '--out', st/'o'])['stopped'] or 'nothing said')
print((G/'home/log/old-set.log').read_text('utf-8')[-400:].split('STREHL_')[-1][:300] if (G/'home/log/old-set.log').exists() else '')
