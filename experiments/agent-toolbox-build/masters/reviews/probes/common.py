import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-masters/scripts')
import glob, io, contextlib, pathlib, json, numpy as np, cv2, bench
from bench import window, lies_on, first_look, mix, pieces, arms
L, F_, X, P_ = (sys.modules[f'bench.{n}'] for n in ('lies_on', 'first_look', 'mix', 'pieces'))
W = 'G:/strehl-work/'; R = pathlib.Path(W + 'tb-review-masters')
N = glob.glob(W + 'qf-scarabglints/whole/green-scarab/hand-*/master.tiff')[0]; C = W + 'qf-pitcard/whole/scarab-cure3/master.tiff'; T = W + 'qf-pitcard/whole/scarab-unset/master.tiff'
FIN = W + 'tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json'
WIN = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0'}
def opened(n):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return window(W + 'tb3-window/store3/' + WIN[n], store=str(R / 'store'))
def more(w):
    m = {'measured': FIN, 'filled_by': w.build}
    if not w.about.get('noise'): m['camera'] = 'ILCE-7CR:100'
    return m
def short(q):
    return {'holds': q.holds, 'kind': q.kind, 'instead': q.instead, 'way': {k.replace('without STREHL_', '-'): None if v is None else tuple(round(x, 2) for x in v) for k, v in q.way.items()}, 'controls': {k.replace('against the fold without STREHL_', '-'): v for k, v in q.controls.items()}, 'fig': {k: (round(v, 6) if isinstance(v, float) else v) for k, v in q.figures.items()}, 'blind': q.blind_to, 'unseen': q.unseen}
