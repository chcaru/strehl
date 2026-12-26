"""Point B: the recovered kernels on the render's own merge against the whole master: where the greatest misses lie, and what is there."""
import sys; from w import *; from scipy import ndimage as nd
import cv2
disp = lambda a, g: (255*np.clip(np.where((v := np.clip(a*g, 0, 1)) <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055), 0, 1)).astype(np.uint8)
rows = []
for name in ('scarab', 'dragonfly', 'beetle'):
    d = WIN[name]; h = head(d); l = np.fromfile(d/'whole.f32', '<f4').reshape(-1, h['rect'][3], h['rect'][2]); rf = REC(name) if name != 'beetle' else G/'out/beetle-finish.json'
    if name == 'beetle':
        r = json.loads((R/'tb3-window/fin/w1/beetle/it6.record.json').read_text()); r['restoration'] = json.loads((R/'tb3-window/fin/w1/beetle/kernels.json').read_text()); r['subject'] = 49.2; rf.write_text(json.dumps(r))
    a, _, _ = finish(d, f'resid-{name}', {}, rf, light=l, extra=('--as-filled',)); t = target(MASTER[name], d); H, W = a.shape[:2]
    np.save(G/'cols'/f'resid-{name}.npy', a)
    q = np.abs(a.astype(np.float64)-t).max(2)*65535; e = np.zeros((H, W), bool); e[256:-256, 256:-256] = True; q = np.where(e, q, 0)
    left, right = q[:, :W//2-40], q[:, W//2+40:]
    print(name, (W, H), 'fit half 99/greatest', round(np.percentile(left[left > 0], 99), 4), round(left.max(), 2), '| judged half', round(np.percentile(right[right > 0], 99), 4), round(right.max(), 2))
    lab, n = nd.label(nd.binary_dilation(q > 1, iterations=6)); print('  places over 1 DN:', n, ' pixels over 1 DN', int((q > 1).sum()), 'over 5', int((q > 5).sum()), 'of', int(e.sum()))
    top = sorted(((float(q[s].max()), s) for s in nd.find_objects(lab)), key=lambda v: -v[0])[:4]
    X, Y = corner(d)
    for v, s in top:
        y, x = np.unravel_index(np.argmax(np.where(lab[s] > 0, q[s], 0)), q[s].shape); y += s[0].start; x += s[1].start
        xu, yu = 9504-1-(x+2*h['rect'][0]), None; ux, uy = y+2*h['rect'][1], 9503-(x+2*h['rect'][0]); tv = t[y, x]*65535; nb = t[max(y-20, 0):y+21, max(x-20, 0):x+21]*65535
        print(f'   {v:.2f} DN at upright ({ux}, {uy}), lying ({x}, {y}): the master there {np.round(tv, 1).tolist()}, brightest within 20 px {nb.max():.0f}, relative {v/max(tv.max(), 1):.2e}; pixels over 1 DN there {int((q[s] > 1).sum())}')
        c = np.s_[y-25:y+25, x-25:x+25]; g = 3/65535*65535/ max(np.percentile(t[c], 60)*6, 1e-4)/3
        z = np.clip(np.abs(a[c].astype(np.float64)-t[c])*65535*50, 0, 255).astype(np.uint8)
        if x > 25 and y > 25: rows.append(np.hstack([np.rot90(k, 1).repeat(4, 0).repeat(4, 1) for k in (disp(t[c], g), disp(a[c], g), z)]))
cv2.imwrite(str(G/'resid.png'), np.vstack(rows)[..., ::-1])
