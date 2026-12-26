"""made.py: on the made stack. (1) no rule: base program against the lane's, every file, card and processor, whole render, fold and
finish; shown to fail by one plane left out and by a haze switch. (2) my own twin of a rule with BOTH bounds, h.x, h.y and an array,
for two constants, and its placebo. (3) a rule's light carried on by finish(light=)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, shutil, struct, subprocess
G = pathlib.Path('G:/strehl-work/tb-review-s3'); B = pathlib.Path('G:/strehl-work/tb-build-s3/bin')
BASE, MINE = B / 'strehl-base.exe', B / 'strehl-s3d.exe'
os.environ.update(BENCH_PROGRAM=str(MINE), BENCH_HOME=str(G / 'home'), BENCH_STORE=str(G / 'home'))
sys.path.insert(0, 'G:/strehl-work/tb-review-s3/at-head/scripts')
import numpy as np, tifffile, bench

HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'BENCH_'))} | {
    'STREHL_CACHE_DIR': str(G / 'cache'), 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
STACK = bench.RENDER | bench.PACE


def files(d):
    out = {}
    for f in sorted(d.rglob('*')):
        if f.suffix in ('.tiff', '.tif'):
            out[f.name] = hashlib.sha256(tifffile.imread(f).tobytes()).hexdigest()[:12]
        elif f.suffix in ('.f32', '.bin'):
            out[str(f.name)] = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
    return out


def run(program, words, more={}):
    d = G / 'out' / 'made'; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    p = subprocess.run([str(program), *(str(w).replace('OUT', str(d)) for w in words)], env=ENV | more, capture_output=True, text=True, encoding='utf8', errors='replace')
    got = files(d)
    return p.returncode, got, p.stderr


made = bench.made_stack()
x, y = made.places['pit']
print('--- 1. bytes without a rule')
for fold in ('auto', 'off'):
    words = ('stack', made.stack, '--merge', 'pyramid', '--srgb', '--out', 'OUT/photo.tiff', '--linear-master', 'OUT/m.tiff',
             '--keep-window', f'{x - 150},{y - 150},300,300,1', '--window-store', 'OUT/store')
    a, b = (run(p, words, STACK | {'STREHL_GPU_FOLD': fold}) for p in (BASE, MINE))
    c = run(MINE, words, STACK | {'STREHL_GPU_FOLD': fold} | HAZE)
    print('whole render, fold', fold, a[0], b[0], len(a[1]), 'same' if a[1] and a[1] == b[1] else 'ANOTHER', '| control', 'differs' if c[1] != b[1] else 'NOT SEEN', a[2][-300:] if a[0] else '')
w = bench.window(made.stack, at=(x, y), size=300, store=made.store)
rule = G / 'rules' / 'one-out.wgsl'
rule.write_text(f'fn bounds(h: Here) -> vec2f {{ return vec2f(f32(h.plane != {w.numbers[4]}), 1.0); }}')
for on in ('card', 'processor'):
    words = ('window', w.folder, '--as-filled', '--on', on, '--filled-by', w.build, '--finish', '--out', 'OUT/f')
    a, b = (run(p, words) for p in (BASE, MINE))
    print('window, fold and finish,', on, a[0], b[0], len(a[1]), 'same' if a[1] and a[1] == b[1] else 'ANOTHER')
words = ('window', w.folder, '--as-filled', '--on', 'card', '--filled-by', w.build, '--out', 'OUT/f')
plain, ruled, again = run(BASE, words), run(MINE, (*words, '--rule', rule)), run(MINE, words)
print('card fold: base', plain[1].get('light-card.f32'), 'one plane out', ruled[1].get('light-card.f32'), 'after it, no rule', again[1].get('light-card.f32'))
bad = G / 'rules' / 'bad.wgsl'; bad.write_text('fn bounds(h: Here) -> vec2f { loop { } return vec2f(1.0); }')
r = run(MINE, (*words, '--rule', bad)); again = run(MINE, words)
print('refused rule: exit', r[0], 'files', len(r[1]), '| next fold', again[1].get('light-card.f32'))

print('--- 2. my twin')
planes = np.array([np.asarray(p) for p in w.planes]); numbers = np.array(w.numbers, 'f4')
rng = np.random.default_rng(7)
arr = rng.integers(numbers.min(), numbers.max() + 1, w.shape).astype('f4')
rows, cols = np.indices(w.shape); x0, y0 = w.where(0, 0)
X, Y = x0 + cols, y0 + rows


def text(c):
    return f'''fn far(h: Here) -> f32 {{ var g = h; g.x += 5.0; g.y -= 2.0; return abs(h.plane - field(NEAR, g)); }}
fn bounds(h: Here) -> vec2f {{
    var out = vec2f(0.0, 1.0);
    if far(h) <= {c:.1f} {{ out.x = 1.0; }}
    if (h.x + 2.0 * h.y) % 7.0 < 3.0 && h.plane > field(NEAR, h) {{ out.y = 0.0; }}
    return out;
}}'''


def twin(opened, c, on):
    """Of each plane: may it name the darkest, may it name the brightest value? Then the light is held between those of the ones that may."""
    beside = arr[np.clip(rows - 2, 0, w.shape[0] - 1), np.clip(cols + 5, 0, w.shape[1] - 1)]
    told = np.roll(numbers, -on)[:, None, None]
    dark = np.abs(told - beside[None]) <= c
    bright = ~(((X + 2 * Y) % 7 < 3)[None] & (told > arr[None]))
    lo = np.where(dark[..., None], planes, np.inf).min(0); hi = np.where(bright[..., None], planes, -np.inf).max(0)
    lo = np.where(np.isfinite(lo), lo, planes.min(0)); hi = np.where(np.isfinite(hi), hi, planes.max(0))
    return np.minimum(np.maximum(opened, lo), hi).astype('f4')


for recipe, name in (({}, 'plain'), (HAZE, 'haze')):
    opened, today = bench.fold(w, recipe, without='clamp').light, bench.fold(w, recipe).light
    got = {}
    for c in (2, 5):
        for on in (0, 3):
            f = bench.fold(w, recipe, rule=text(c), fields={'near': arr}, placebo=on or None)
            t = twin(opened, c, on); got[c, on] = f.light
            print(name, 'reach', c, 'placebo', on, 'differ from twin', int((f.light != t).sum()), 'of', t.size, '| from today', int((f.light != today).sum()),
                  '| the other constant\'s twin', int((f.light != twin(opened, 7 - c, on)).sum()), '| the unshifted twin', int((f.light != twin(opened, c, 0)).sum()))
print('--- 3. the mark')
a = bench.fold(w, {}, rule=text(5), fields={'near': arr})
f = bench.finish(w, light=a.light)
own = bench.finish(w)
print('finish(light=a.light) taken; says of a rule:', 'rule' in (repr(f) + json.dumps(f.about)).lower(), '| differs from the ordinary finish by', float(np.abs(f.light - own.light).max() * 65535), 'of 65535')
print(repr(f)); print('about keys', sorted(f.about))
for call in (dict(rule=text(5)), dict(fields={'near': arr})):
    try:
        bench.finish(w, **call); print('finish took', list(call))
    except Exception as e:
        print('finish refuses', list(call), type(e).__name__, str(e)[:120])
np.save(G / 'home/finished-by-rule.npy', f.light)
