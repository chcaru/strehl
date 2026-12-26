import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py')
"""Point G, line O: the switch unset and `off` against the base build (701af5dcf, the same engine as 0ea48fe01), and on: card against processor. My own made stack, 3072 x 2560."""
import sys, shutil; from w import *
S = G/'made/mine'; O = G/'made/bytes'; O.mkdir(parents=True, exist_ok=True)
if not S.is_dir(): subprocess.run([sys.executable, '-B', str(G/'py/mystack.py'), str(S), '16'], check=True)
def run(tag, exe, stack, dev, more):
    o = O/tag; o.mkdir(exist_ok=True); [q.unlink() for q in o.iterdir() if q.is_file()]
    r = call('stack', stack, '--merge', 'pyramid', '--srgb', '--out', o/'photo.tiff', '--linear-master', o/'master.tiff', exe=G/'bin'/exe, STREHL_GPU_FOLD='auto' if dev == 'card' else 'off', STREHL_OPTICAL_RESTORE_CUTOFF='0.62,0.70,0.80', **more); (o/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
    return {p.name: p for p in sorted(o.iterdir()) if p.suffix in ('.tiff', '.tif')}
def pages(p):
    with tifffile.TiffFile(p) as t: return [np.array(q.asarray()) for q in t.pages]
def diff(a, b):
    out = []
    for n in sorted(set(a) | set(b)):
        if n not in a or n not in b: out.append(f'{n}: only in one'); continue
        u, v = pages(a[n]), pages(b[n]); out.append(f'{n} {[q.shape for q in u]}: {sum(int((p != q).sum()) if p.shape == q.shape else -1 for p, q in zip(u, v))} values differ, file the same bytes {a[n].read_bytes() == b[n].read_bytes()}')
    return out
D = dict(STREHL_DEPTH_MAP='on', STREHL_PIXEL_SHIFT='remosaic'); g = 'STREHL_GLINT_LAYER_SPARE'; on = {}
for t, more in (('today', D), ('ring, radius 8', D | RING)):
    for dev in ('card', 'processor'):
        b = run('b', 'base.exe', S, dev, more)
        for w_, m in (('unset', {}), ('off', {g: 'off'})): print(t, dev, w_, *diff(b, run('n', 'strehl.exe', S, dev, more | m)), sep='\n   ', flush=True)
        on[dev] = run('on-'+dev, 'strehl.exe', S, dev, more | {g: 'vouched'}); print(t, dev, 'vouched against off, must differ', *diff(b, on[dev]), sep='\n   ', flush=True)
        print('   ', [l[:200] for l in (O/f'on-{dev}/log.txt').read_text(encoding='utf8').splitlines() if 'vouches' in l][-1:])
    print(t, 'vouched, card against processor', *diff(on['card'], on['processor']), sep='\n   ', flush=True)
r = {}
for a, more in dict(r1=('base.exe', D), r2=('strehl.exe', D)).items(): r[a] = run('g-'+a, more[0], S, 'card', more[1] | {g: 'vouched'})
print('round 1 against round 2, vouched, card', *diff(r['r1'], r['r2']), sep='\n   ')
o = run('silent', 'strehl.exe', S, 'card', D | {g: 'vouched', 'STREHL_DEPTH_DEVICE': 'off'}); print('attack on mend 5, the depth energies on the processor and the fold on the card:', *[l[:230] for l in (O/'silent/log.txt').read_text(encoding='utf8').splitlines() if 'glint layer' in l or 'SPARED' in l], sep='\n   ')
