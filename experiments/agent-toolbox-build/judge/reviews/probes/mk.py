# masters of known harm and of known nothing. sources are only read.
import sys, shutil, pathlib, types
import numpy as np, cv2, tifffile
import bench; J = sys.modules['bench.judge']
R = pathlib.Path('G:/strehl-work/tb-review-judge/m'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole'); S3 = pathlib.Path('G:/strehl-work/tb3-window/store3')
def animal(src):
    S = J._photograph(MW/src/'master.tiff')
    m, how = J._animal(types.SimpleNamespace(size=S.size, base=types.SimpleNamespace(S=S)), None)
    m = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((5,5), np.uint8)).astype(np.float32), (0,0), 2)
    return S, np.ascontiguousarray(np.rot90(m, -S.turn))            # back to how the file lies
def make(src, name, how, window, seed=0):
    out = R/name; out.mkdir(); f = out/'master.tiff'
    S, m = animal(src); shutil.copyfile(MW/src/'master.tiff', f)
    a = tifffile.memmap(f, mode='r+'); H, W = a.shape[:2]
    if how == 'grain':
        w = J._window(S3/window, S.size).wide
        M = J._matrix([w], types.SimpleNamespace(names=['a','b'], base=types.SimpleNamespace(S=S))); back = np.linalg.inv(M.astype(float)).astype(np.float32)
        dark, slope = (w.about.get('noise') or [[1.8,.4]]*3)[1]
    r = np.random.default_rng(seed); src_ = tifffile.memmap(MW/src/'master.tiff', mode='r')
    for y in range(0, H, 512):
        t, b = max(y-32,0), min(y+544,H); x = np.array(src_[t:b], np.float32)
        if how == 'blur': z = cv2.GaussianBlur(x, (0,0), .7)
        else:
            c = x @ back; n = r.standard_normal(c.shape).astype(np.float32); n = cv2.GaussianBlur(n, (0,0), .6); n /= n.std()
            z = (c + n*.5*np.sqrt(np.maximum(c,0)*slope + dark)) @ M
        k = cv2.resize(m, (W, H//8*8), interpolation=cv2.INTER_LINEAR)[t:b] if y == -1 else cv2.resize(m[t//8:-(-b//8)], (W, (-(-b//8)-t//8)*8), interpolation=cv2.INTER_LINEAR)[t-t//8*8:][:b-t]
        if len(k) < b-t: k = np.pad(k, ((0,b-t-len(k)),(0,0)), mode='edge')
        z = x + (z-x)*k[..., None]
        a[y:min(y+512,H)] = z[y-t:min(y+512,H)-t]
    a.flush(); print(name, 'changed share', float((np.abs(a[::16,::16]-src_[::16,::16]).max(-1)>0).mean()))

make('beetle-unset', 'soft-beetle2', 'blur', None)


