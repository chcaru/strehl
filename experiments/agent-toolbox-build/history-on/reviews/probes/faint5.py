"""Round five, F12 on the layer's OWN pixels: a square 400 px wide on black ground whose mask climbs from 0 to 1 over 150 px. What is seen where the mask is faint?"""
src = open(r'G:\strehl-work\tb-review-history-on\probes\layer5.py', encoding='utf-8').read(); exec(src.split("for who in [a for a")[0].split('"""', 2)[2].replace("PLACE = {'on the ground': (2750, 120, 100, 100), 'over the edge': (2480, 480, 160, 120)}", "PLACE = {}"))
n = 400; i = np.arange(n); r = np.minimum(i, n - 1 - i) + 1; m = np.clip(np.minimum.outer(r, r) / 150, 0, 1).astype('f4'); a, b = 2740, 20
g = bh.layer(P(), np.zeros((n, n, 3), 'f4') + (.05, .4, .6), at=(a, b), inside=m, before='curve', marks=['drawn'], name='soft'); rec = json.loads(e.read_text('utf-8')); plain = {k: v for k, v in rec.items() if k != 'layers'} | {'version': 1}
for who in ('old', 'head'):
    A, B, C = (read(dev(WHO[who], nn + '.tiff', rr | kk, None, [])).astype('i4') for nn, rr, kk in (('w', rec, KEY), ('o', plain, KEY), ('k', rec, {})))
    s = np.s_[b:b + n, a:a + n]; off = abs(A - B).max(-1); inn = off[s].copy(); black = B[s].max(-1) == 0; off[s] = 0; say(who, f'beside it {np.count_nonzero(off)} px; black ground under the layer {black.sum()} px')
    for lo, hi in ((0, .007), (.007, .014), (.014, .02), (.02, .04), (.04, .08)):
        z = black & (m > lo) & (m <= hi)
        if z.any(): say(f'   mask {lo} to {hi}', f'{z.sum()} px, lit {(inn[z] > 0).mean():.2f} of them, in the middle {np.median(inn[z]) / 257:.1f} of 255; alike the same place with no key at all {(abs(A[s][z] - C[s][z]).max(-1) <= 257).mean():.2f}; with no key {np.median(C[s][z].max(-1)) / 257:.1f}')
