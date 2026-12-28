"""mix and pieces on the lane's real pair, with the lane's own rule, its places held back and its pieces given back: the same bytes as its reviewed mixer? And peaks of private memory."""
from common import *
import ctypes, tifffile, importlib.util, shutil, ctypes.wintypes as wt
class PMC(ctypes.Structure): _fields_ = [('cb', wt.DWORD), ('f', wt.DWORD)] + [(n, ctypes.c_size_t) for n in ('pws', 'ws', 'qpp', 'qp', 'qpn', 'qn', 'pagefile', 'peak')]
def peak():
    p = PMC(); p.cb = ctypes.sizeof(p); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = wt.HANDLE; f = k.K32GetProcessMemoryInfo; f.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]; f(k.GetCurrentProcess(), ctypes.byref(p), p.cb); return f'{p.peak / 2**30:.2f} GB at most, {p.pagefile / 2**30:.2f} now'
def load(n):
    s = importlib.util.spec_from_file_location('lane_' + n, f'C:/strehl-scratch/impl/wt/tb-review-masters/experiments/quality-fixes-2026-12-18/qf-scarabglints/{n}.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
M, H = load('mask'), load('hand'); Q = pathlib.Path(W + 'qf-scarabglints'); T3 = Q / 'mixed-TRIAL-3'
if __name__ == '__main__':
    gone = np.rot90(np.load(Q / 'mixed-TRIAL-1/judged/gone.npy', mmap_mode='r'), 1); print('start', peak(), flush=True)
    for name, rule in (('upright', lambda o, u: M.rule(o, u)), ('as the lane laid it', lambda o, u: np.rot90(M.rule(np.ascontiguousarray(np.rot90(o, -1)), np.ascontiguousarray(np.rot90(u, -1))), 1))):
        out = R / 'out/mix'; shutil.rmtree(out, ignore_errors=True); k = mix(C, N, rule, out, held=H.HELD, back=gone); print(name, k, flush=True); print('  ', peak())
        a, b = (tifffile.memmap(f, mode='r') for f in (k.file, T3 / 'master.tiff')); n = 0; most = 0.
        for y in range(0, len(a), 512): d = np.abs(np.asarray(a[y:y + 512]) - np.asarray(b[y:y + 512])).max(2); n += int((np.asarray(a[y:y + 512]).view(np.uint32) != np.asarray(b[y:y + 512]).view(np.uint32)).any(2).sum()); most = max(most, float(d.max()))
        m3 = np.rot90(np.load(T3 / 'mask.npy', mmap_mode='r'), 1); print('   against the lane\'s mix: px that differ', n, 'most', most, '; masks differ at', int((m3 != k.mask).sum()), 'px, most', int(np.abs(m3.astype(int) - k.mask).max()), '; same file size', pathlib.Path(k.file).stat().st_size == (T3 / 'master.tiff').stat().st_size, flush=True); del a, b
    print(first_look(k.file), flush=True); print('shifts', {k_: tuple(round(x, 4) for x in v) for k_, v in k.shifts.items()})
    line = cv2.imread('C:/strehl-scratch/impl/wt/tb-review-masters/finishes/green-scarab-a2/chosen/outline.png', 0) > 127; shutil.rmtree(R / 'out/sheets', ignore_errors=True)
    p = pieces(k, {'cure': C, 'new': N, 'the mix': k.file}, R / 'out/sheets', animal=line, most=60); print(p, flush=True); print('  ', peak()); print('on the edge', sum(r['on edge'] for r in p.rows))
    f = pieces(k, line=1 / 255); print('line 1/255:', f.count, f.px, f'{f.share:.4%}', f.faint)
    b = p.back({1: 'x', p.count: 'y'}); print(b, '  ', peak()); r = p.rows[0]; print('all of piece 1 gone', bool(b.on[p._labels == r['label']].all()), 'others touched', int((b.on & (p._labels > 0) & (p._labels != r['label']) & (p._labels != p.rows[-1]['label'])).sum()), 'soft px that go', int((b.on & (p._labels == 0)).sum()))
    l = p.lot(12, seed=5); print('by lot', l[:2], 'all in the mask', all(k.mask[y, x] >= 128 for _, (x, y) in l), 'least apart', min(np.hypot(a[1][0] - b_[1][0], a[1][1] - b_[1][1]) for i, a in enumerate(l) for b_ in l[:i]))
