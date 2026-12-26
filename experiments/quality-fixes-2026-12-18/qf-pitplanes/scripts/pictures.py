"""Through the owner's Develop settings, with the bench: whole pictures of every arm. The cure's own master (limit 3), and on it, at each pit, what the mix changed in the finished light.
    python -B pictures.py      leaves the kept pictures in the store, and data/dev-<arm>.npz with 160 px round every pit, 16 bits"""
from common import *
import shutil, folds
from bench import stack, develop
W = pathlib.Path('G:/strehl-work/qf-pitcard/whole'); ST = P / 'store'
shutil.copyfile('G:/strehl-work/tb3-eye-and-hand/gs/owner-edits.json', ST / 'owner-edits.json')
(ST / 'stacks.json').write_text(json.dumps({'stacks': {k: {'renders': [str(W / v / 'master.tiff')], 'turn': 1, 'settings': str(ST / 'owner-edits.json')} for k, v in (('cure3', 'scarab-cure3'), ('chosen', 'scarab-unset'))}}))
ALL = [dict(p, window=n) for n in ('six', 'left', 'top') for p in folds.pits(n)]; F = 80
def patches(arm):
    out = []
    for p in ALL:
        s = f"{p['x']}-{p['y']}-fin-"; a = np.load(D / p['window'] / f'{s}{arm}.npy'); out.append((p['x'] - F, p['y'] - F, a if arm == 'shot' else a - np.load(D / p['window'] / f'{s}cure.npy')))
    return out
def laid(arm):
    own = patches(arm)
    def light(p):
        o = p.light.copy(); px, py = p.at; h, w = o.shape[:2]
        for x, y, a in own:
            x0, y0, x1, y1 = max(px, x), max(py, y), min(px + w, x + 2 * F), min(py + h, y + 2 * F)
            if x0 < x1 and y0 < y1:
                t, q = np.s_[y0 - py:y1 - py, x0 - px:x1 - px], a[y0 - y:y1 - y, x0 - x:x1 - x]
                o[t] = q if arm == 'shot' else o[t] + q
        return o
    light.__name__ = arm; return light
if __name__ == '__main__':
    for arm in ('cure', 'chosen', 'mine', 'placebo', 'hard', 'disc', 'shot'):
        if (D / f'dev-{arm}.npz').exists(): continue
        folds.quiet(); S = stack('chosen' if arm == 'chosen' else 'cure3')
        a = develop(S, {}, name='as-it-is') if arm in ('cure', 'chosen') else develop(laid(arm), {}, name=arm, like=S)
        v = a.whole(); np.savez(D / f'dev-{arm}.npz', **{f"{p['x']}-{p['y']}": np.array(v[p['y'] - F:p['y'] + F, p['x'] - F:p['x'] + F]) for p in ALL}); print(arm, v.shape, flush=True)
