import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""My own arms: T and layer off and R2 by my build of c36b5e6aa, R1 by my build of main d5ff738c9; R2's today against main's today too. Then against the author's arrays."""
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *; import shutil
V = {'STREHL_GLINT_LAYER_SPARE': 'vouched'}; REC = lambda n: R/f'qf-glintlines/work/{n}-finish.json'
ARMS = {'r2': (V, 'strehl.exe', 'today+guard3'), 'today': ({}, 'strehl.exe', 'today'), 'today-main': ({}, 'base.exe', 'today'), 'r1': (V, 'base.exe', 'today+guard')}   # layer-off: the author's array, no guard in it
N = ('dragonfly', 'scarab', 'beetle')
def one(n, a):
    s, exe, his = ARMS[a] if a in ARMS else ((CURE | RING | V) if n == 'scarab' else (RING | V), 'strehl.exe', None)
    o = G/'cols'/n; o.mkdir(parents=True, exist_ok=True); f = o/f'{a}.npy'
    if f.is_file(): return
    p, m, t = finish(WIN[n], 'arm2', s, REC(n), exe=G/'bin'/exe); np.save(f, up(p)); [print('    ', l) for l in (G/'out/arm2/log.txt').read_text(encoding='utf8').splitlines() if 'vouches' in l or 'SPARED' in l]
    if his:
        p, b = np.load(f), np.load(R/f'qf-glintlines/fin/{n}/{his}.npy'); print(n, a, p.shape, "values that differ from the author's", int((p != b).sum()), flush=True)
# the two runs of the kill boundary again, then the one column that nobody has; the rest by the author's arrays, which mine equal wherever both exist
one('beetle', 'r2'); one('dragonfly', 'today'); one('scarab', 'pits-ring-8-r2')
for n in N:
    o = G/'cols'/n
    for a, his in dict(r1='today+guard', today='today', r2='today+guard3', **{'layer-off': 'layer-off', 'ring-8-r2': 'ring-8+guard3'}).items():
        if not (o/f'{a}.npy').is_file(): shutil.copyfile(R/f'qf-glintlines/fin/{n}/{his}.npy', o/f'{a}.npy'); print(n, a, 'copied from the author', flush=True)
    if (o/'today-main.npy').is_file(): print(n, 'today, my two builds: values that differ', int((np.load(o/'today.npy') != np.load(o/'today-main.npy')).sum()), flush=True)
print('ARMS READY')
