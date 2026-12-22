"""Review of qf-closeupp0: the owner's own saved develop for this animal, carried onto a close-up.

    python -I ownrecipe.py <owner edits json> <lane's recipe with the close-up's ground key> <reg json close -> published> <exposure stops> <out json>

The published file was made with Adaptive (a 20 x 13 grid of tone curves over the frame). Its grid is read here at the
place on the animal each cell of the close-up's grid falls on (bilinear), so the same part of the animal gets the same
curve. Exposure acts before Adaptive in the engine (recipe-prepared.rs, apply_pixel), so matching the level
first gives the curves the light they were made for. The level to match is the one after the master's own placement: a
master carries its white (DisplayBaseline), 0.2564 published, 0.3350 survey, 1.1228 night 11, and develop divides by it
before the exposure. So exposure = scene-linear difference + log2(own white / published white): survey 0.53 + 0.39 =
0.91, night 11 -2.11 + 2.13 = 0.02. (A first pair of exports left the whites out and is not used.) The heals and the scale bar are left out."""
import json, struct, sys
import numpy as np
own, key, reg, ev, out = sys.argv[1:6]
r = json.load(open(own)); k = json.load(open(key)); M = np.array(json.load(open(reg))['M_close_to_wide'])
def dec(h, n): return np.array(struct.unpack('>%df' % n, bytes.fromhex(h.split(':')[1])), np.float32)
def enc(v): return 'f32hex:' + struct.pack('>%df' % v.size, *v.ravel().tolist()).hex()
s = r['spatial'][0]; w, h, L = s['width'], s['height'], s['levels']; W, H = 9504, 6336
for f in ('tone_ev', 'color_gain'):
    g = dec(s[f], w * h * L).reshape(h, w, L); o = np.empty_like(g)
    for y in range(h):
        for x in range(w):
            q = M @ np.array([x / (w - 1) * W, y / (h - 1) * H, 1.0])
            u, v = np.clip(q[0] / W * (w - 1), 0, w - 1 - 1e-6), np.clip(q[1] / H * (h - 1), 0, h - 1 - 1e-6)
            i, j = int(u), int(v); a, b = u - i, v - j
            o[y, x] = (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b
    s[f] = enc(o)
r['global']['exposure'] = float(ev); r['heals'] = []; r['backdrop'] = k['backdrop']; r['ground_key_seeded'] = True
r.pop('scale_bar', None)
json.dump(r, open(out, 'w', newline='\n'), indent=1)
print(out, r['global'], r['backdrop'])
