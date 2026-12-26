"""The arms of lane qf-glintlines, finished on kept windows. fin.py <dragonfly|scarab|beetle> [arm ...]; every arm without and with the guard."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import json, os, pathlib, sys
import numpy as np
ME = pathlib.Path('G:/strehl-work/qf-glintlines'); B = pathlib.Path('G:/strehl-work/tb3-window'); H = ME/'store'/'home'; H.mkdir(parents=True, exist_ok=True); P = os.environ.get('FIN_PROGRAM', str(ME/'bin/strehl-r2.exe')); TAG = os.environ.get('FIN_TAG', '3')   # the guard's build: '' round 1 (strehl-s0.exe), 3 round 2
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=P, BENCH_AUTHOR='qf-glintlines', TEMP=str(ME/'tmp'), TMP=str(ME/'tmp'), LOCALAPPDATA=str(ME/'local'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-glintlines/scripts')
import bench
from bench import finish
GUARD = {'STREHL_GLINT_LAYER_SPARE': 'vouched'}
RING = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_RADIUS': '8'}
PITS = {'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ARMS = {'today': {}, 'ring-8': RING, 'pits-ring-8': PITS | RING, 'rule': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, 'rule-ring-8': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'} | RING}
SUB = {'dragonfly': ('6aaa06c6b26f', 114.7), 'scarab': ('6aaa06c6b26f', 81.5), 'beetle': ('083262495d74', 49.2)}
class All(bench.finish.__wrapped__.__globals__['Finish']):
    def __init__(self, w, about, said, lying): super().__init__(w, about | {'left_out': 0, 'true_from_border': 0}, said, lying); self.about = about
bench.finish.__wrapped__.__globals__['Finish'] = All
def window(n): w = bench.Window(B/'store3'/n, P, H, 1); return bench.Window(B/'store3'/n, P, H, 1, w._rect)
def record(n):
    d = B/'fin/w1'/n; r = json.loads((d/'it0.record.json').read_text()); r['restoration'] = json.loads((d/'kernels.json').read_text()); r['subject'] = SUB[n][1]
    f = ME/'work'/f'{n}-finish.json'; f.write_text(json.dumps(r)); return f
def run(w, n, sets, **k): return finish(w, sets, on='processor', measured=record(n), camera='ILCE-7CR:100', filled_by=SUB[n][0], **k)
if __name__ == '__main__':
    n = sys.argv[1]; out = ME/'fin'/n; out.mkdir(parents=True, exist_ok=True); w = window(n); (out/'origin.json').write_text(json.dumps(w.where(0, 0)))
    want = sys.argv[2:] or [a+g for a in ARMS for g in ('', '+guard')]+['layer-off']
    for a in want:
        s = {'STREHL_GLINT_LAYER': 'off'} if a == 'layer-off' else ARMS[a.removesuffix('+guard')] | (GUARD if a.endswith('+guard') else {})
        n_ = a+(TAG if a.endswith('+guard') else ''); f = run(w, n, s); np.save(out/f'{n_}.npy', f.light.astype(np.float32)); np.save(out/f'{n_}.merge.npy', f.merge.astype(np.float32)); (out/f'{n_}.json').write_text(json.dumps(f.about | {'recipe': s}, indent=1, default=str)); print(n, a, f.light.shape, flush=True)
