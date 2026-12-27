"""What passed in silence and no longer does, on a drawn stack: python -B silent.py <main's exe> <this branch's exe> <scratch folder>
It takes about a minute and one turn at the card for each step. LOCALAPPDATA, TEMP and TMP are set by whoever starts it."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, shutil
old, new, G = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); T = pathlib.Path(__file__).resolve().parents[3]
shutil.rmtree(G/'store-old', ignore_errors=True); (G/'store-old').mkdir()
os.environ.update(BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='tb-engine-recipe', BENCH_HOME=str(G/'home'), BENCH_STORE=str(G/'store-old'), BENCH_PROGRAM=new)
sys.path.insert(0, str(T/'scripts')); import bench
m = bench.made_stack()
at = m.places['pit']
w = bench.window(m.stack, at=at, size=200, store=m.store, program=new)
r = json.loads((w.folder/'finish.json').read_text()); print('its own restoration:', r['restoration'] if isinstance(r['restoration'], str) else 'kernels', '| names its stack:', bool(r['files']))
taps = [-.3/81]*81; taps[40] += 1.3
f = G/'store-old/given.json'; f.write_text(json.dumps(r | {'restoration': {'Kernels': [{'radius': 4, 'taps': taps}]*3}}))
S = {'STREHL_RESTORE_FROM': str(f)}
def ask(what, do):
    print('==', what, flush=True)
    try: print('   made:', type(do()).__name__, flush=True)
    except Exception as e: print('   REFUSED', type(e).__name__, str(e)[-420:], flush=True)
ask('a fill by the old program', lambda: bench.window(m.stack, at=at, size=200, store=m.store, program=old, switches=S))
ask('a fill by the new one', lambda: bench.window(m.stack, at=at, size=200, store=m.store, program=new, switches=S))
ask('finish by the new one', lambda: bench.finish(w, S))
other = G/'store-old/other.json'; other.write_text(json.dumps(json.loads(f.read_text()) | {'files': 'ab'*32}))
ask('finish with another stack\'s file', lambda: bench.finish(w, {'STREHL_RESTORE_FROM': str(other)}))
nobodys = G/'store-old/nobodys.json'; nobodys.write_text(json.dumps({k: v for k, v in json.loads(f.read_text()).items() if k != 'files'} | {'key': None}))
ask('finish with a file that names no stack', lambda: bench.finish(w, {'STREHL_RESTORE_FROM': str(nobodys)}))
five = G/'store-old/five.json'; five.write_text(json.dumps(r | {'restoration': {'Kernels': [{'radius': 4, 'taps': [5*t for t in taps]}]*3}}))
ask('finish with kernels that sum to 5', lambda: bench.finish(w, {'STREHL_RESTORE_FROM': str(five)}))
