"""Shared: the guard, the paths, the kept windows (read only) and the bench. Imported first by every script here."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, json
P = pathlib.Path('G:/strehl-work/qf-pitplanes'); D = P / 'data'
os.environ.update(BENCH_STORE=str(P / 'store'), BENCH_HOME=str(P / 'home'), BENCH_LANE='qf-pitplanes', BENCH_LOCKS='C:/strehl-scratch/impl/locks',
                  BENCH_PROGRAM='G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe', BENCH_HISTORY='G:/strehl-work/help-run/bin/strehl-history-main-4abc586fd.exe',
                  LOCALAPPDATA=str(P / 'local'), TEMP=str(P / 'tmp'), TMP=str(P / 'tmp'), RAYON_NUM_THREADS='8')
import numpy as np, cv2
cv2.setNumThreads(4)
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-pitplanes/scripts')
import bench
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
WIN = {'low': 'scarab', 'left': '300be2a2eb35247acef07706', 'top': '0d51e8906c6fe35784abf9c0', 'six': '5bd5b2be4ecc1693306c57e6'}
def win(n): return bench.Window((P / 'store' if n == 'six' else KEPT) / WIN[n], os.environ['BENCH_PROGRAM'], P / 'store', 1).wide
def blur(a, s): return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
def cells(a, c):
    ny, nx = a.shape[0] // c, a.shape[1] // c
    return a[:ny * c, :nx * c].reshape(ny, c, nx, c).swapaxes(1, 2).reshape(ny, nx, c * c)
