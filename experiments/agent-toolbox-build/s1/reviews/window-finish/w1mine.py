"""Point A: W1 on my own made stack. Whole render with a kept window, both by my build; then finishes of the window.
w1mine.py card|processor"""
import sys; from w import *
on = sys.argv[1]; S = G/'made/mine'; O = G/'made'/f'whole-{on}'; O.mkdir(exist_ok=True)
CUT = '0.62,0.70,0.80'
SW = dict(STREHL_PIXEL_SHIFT='remosaic', STREHL_GPU_FOLD='auto' if on == 'card' else 'off', STREHL_OPTICAL_RESTORE_CUTOFF=CUT, STREHL_HIGHLIGHT_REPORT=str(O/'hl.jsonl'))
if not (O/'master.tiff').is_file():
    r = call('stack', S, '--merge', 'pyramid', '--srgb', '--out', O/'photo.tiff', '--linear-master', O/'master.tiff', '--keep-window', '1300,1000,360,360', '--window-store', O/'store', **SW)
    (O/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
d = next(p for p in (O/'store').iterdir() if (p/'window.json').is_file()); h = head(d); print('rect', h['rect'], 'grid', h['grid'], 'place', h['place'], [p.name+' '+str(p.stat().st_size) for p in d.iterdir()])
t = target(O/'master.tiff', d); x, y, w, hh = [2*v for v in h['rect']]
def say(tag, a):
    D = (a != t).any(2); yy, xx = np.mgrid[:hh, :w]; far = np.full(D.shape, 10**6)
    if x: far = np.minimum(far, xx)
    if y: far = np.minimum(far, yy)
    if x+w < 2*h['grid'][0]: far = np.minimum(far, w-1-xx)
    if y+hh < 2*h['grid'][1]: far = np.minimum(far, hh-1-yy)
    e = far >= 256; v = np.abs(a.astype(np.float64)-t)[e]*65535; v = v if v.size else np.zeros(1)
    e9 = far >= min(896, far.max()-40); u = np.abs(a.astype(np.float64)-t)[e9]*65535
    print(f'{tag}: deepest difference {far[D].max() if D.any() else None} px in; from 256 px: {int((a != t)[e].sum())} of {int(e.sum())*3} differ, 99 % {np.percentile(v,99):.4f}, greatest {v.max():.3f}; from {min(896, far.max()-40)} px: greatest {u.max():.4f}', flush=True)
same = d/'whole.f32'; W0 = np.fromfile(same, '<f4').reshape(-1, h['rect'][3], h['rect'][2])
def go(tag, sets=None, rec=None, light=W0, extra=('--as-filled',), dev=on):
    a, m, told = finish(d, f'mine-{on}-{tag}', sets, rec, light=light, on=dev, extra=extra); say(tag, a); return a, m, told
_, _, told = go('same light'); print(told)
_, m, _ = go('its own fold', light=None)
go('same light, the other device', dev='processor' if on == 'card' else 'card')
# must fail: mine. The increment's noise gate off; the finishing record of ANOTHER camera noise; the ceilings forgotten; gains a third of a percent off
rec = json.loads((d/'finish.json').read_text())
print({k: (v if k != 'restoration' else [q['radius'] for q in v['Kernels']] if isinstance(v, dict) else v) for k, v in rec.items()})
def changed(name, **k): f = G/'out'/f'{name}.json'; f.write_text(json.dumps(rec | k)); return f
go('noise gate off', {'STREHL_RESTORE_NOISE_GATE': 'off'})
go('the noise of ISO 200', rec=changed('iso', noise=[[2*a, b] for a, b in rec['noise']]))
go('no shorter exposure', rec=changed('ceil', ceiling=None, ceilings=[1.0]))
k = json.loads(json.dumps(rec['restoration'])); q = k['Kernels'][1]; n = len(q['taps'])//2; q['taps'][n] += 1e-3; q['taps'][n+1] -= 1e-3
go('one tap of green moved by a thousandth', rec=changed('tap', restoration=k))
go('subject level a tenth higher', rec=changed('subj', subject=1.1*rec['subject'] if rec['subject'] else None))
l = W0.copy(); l[1, 300, 300] += 1; go('one sample of the light one step higher', light=l)
