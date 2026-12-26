import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py')
"""Point A: the made controls through the engine: today, today + guard, layer off, ring 8, ring 8 + guard, two noises. What the guard changes on ground with nothing to vouch for."""
import sys, shutil; from w import *; from scipy import ndimage as nd
C = G/'made'; C.mkdir(exist_ok=True)
for more in ({'STREHL_PIXEL_SHIFT': 'off'}, {'STREHL_PIXEL_SHIFT': 'off', 'STREHL_DEPTH_DEVICE': 'off'}):   # attack on mend 5: the fold on the card, the depth energies on the processor
    o = C/'silent'; o.mkdir(exist_ok=True); r = call('stack', C/'mine', '--merge', 'pyramid', '--srgb', '--out', o/'photo.tiff', exe=G/'bin/strehl.exe', check=False, STREHL_GPU_FOLD='auto', STREHL_GLINT_LAYER_SPARE='vouched', **more)
    print('SILENT', more, 'exit', r.returncode, *[l[:230] for l in (r.stdout+r.stderr).splitlines() if 'glint layer' in l or 'SPARED' in l or l.startswith('Error')], 'END', sep='\n   ', flush=True)
for s in (1, 2):
    if not (C/f'control-{s}').is_dir(): subprocess.run([sys.executable, '-B', str(G/'py/control.py'), str(C/f'control-{s}'), str(s), '12'], check=True)
T = json.loads((C/'control-1.truth.json').read_text()); g = {'STREHL_GLINT_LAYER_SPARE': 'vouched'}; A = {'today': {}, 'today+guard': g, 'today+guard2': g, 'off': LAYEROFF}; M = {}
for s in (1, 2):
    for a, more in A.items():
        o = C/f'flat-{s}-{a}'; o.mkdir(exist_ok=True)
        if not (o/'master.tiff').is_file():
            r = call('stack', C/f'control-{s}', '--merge', 'pyramid', '--srgb', '--out', o/'photo.tiff', '--linear-master', o/'master.tiff', exe=G/'bin'/('base.exe' if a == 'today+guard' else 'strehl.exe'), STREHL_PIXEL_SHIFT='remosaic', STREHL_GPU_FOLD='auto', **more); (o/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
        M[s, a] = tifffile.imread(o/'master.tiff').astype(np.float64)*65535; print(s, a, M[s, a].shape, [l[:170] for l in (o/'log.txt').read_text(encoding='utf8').splitlines() if 'vouches' in l or 'cores' in l][-2:], flush=True)
H, W = M[1, 'off'].shape[:2]; y, x = np.mgrid[:H, :W]; near = np.full((H, W), 1e9); 
for t, gx, gy, r, *_ in T:
    if t == 'glint': near = np.minimum(near, np.hypot(x-gx, y-gy)-r)
line = np.zeros((H, W), bool)
for t, gx, gy, *_ in T:
    if t == 'line': line[gy-26:gy+27, int(gx)-5:int(gx)+6] = True
P = {'lit ground, glints, no line': (x > 180) & (x < W/2-20) & (y > 180) & (y < H/2-20), 'dark ground, glints, no line': (x > W/2+20) & (x < W-180) & (y > 180) & (y < H/2-20), 'lit ground, glint and line': (x > 180) & (x < W/2-20) & (y > H/2+20) & (y < H-180), 'lines alone': (x > W/2+20) & (x < W-180) & (y > H/2+20) & (y < H-180)}
for base, gg in (('today', '+guard'), ('today', '+guard2')):
    for p, m in P.items():
        a, b, off = M[1, base], M[1, base+gg], M[1, 'off']; ch = m & (np.abs(a-b).max(2) > 2); lay = m & (np.abs(a-off).max(2) > 2); out = ch & (near > 6) & ~line; sd = lambda q, u: float(np.median(np.abs((M[1, q]-M[2, q])[..., 1][u]))*1.4826/np.sqrt(2)) if u.sum() > 50 else float('nan'); mean = lambda q, u: float(np.median(M[1, q][..., 1][u])) if u.sum() else float('nan')
        print(f'{base}{gg} | {p}: layer drew {lay.sum()} px, guard changed {ch.sum()} ({ch.sum()/max(lay.sum(),1):.3f}); of these on ground, over 6 px from a glint and off the lines {out.sum()}; there, green median without/with/off {mean(base,out):.1f}/{mean(base+gg,out):.1f}/{mean("off",out):.1f}, noise {sd(base,out):.2f}/{sd(base+gg,out):.2f}/{sd("off",out):.2f}; greatest change there {np.abs(a-b)[out].max() if out.any() else 0:.0f} DN', flush=True)
hp = lambda v: (lambda r: nd.gaussian_filter(r, .5)-nd.gaussian_filter(r, 1.8))(np.sqrt(np.clip(v[..., 1], 0, None)/65535+2e-4))
F = {q: hp(M[1, q]) for q in A}
for base in ('today',):
    s = {k: [] for k in (base, base+'+guard', base+'+guard2')}
    for t, gx, gy, *_, where in T:
        if t == 'line' and where == 'beside': u = np.s_[gy-14:gy+15, int(gx)-4:int(gx)+5]; r = F['off'][u]; [s[k].append(float((F[k][u]*r).sum()/(r*r).sum())) for k in s]
    print(base, 'lines beside a glint, share of the layer-off fine structure:', {k: f'{sum(v < .8 for v in map(float, q))} of {len(q)} under 0.80, least {min(q):.2f}, median {np.median(q):.2f}' for k, q in s.items()})
