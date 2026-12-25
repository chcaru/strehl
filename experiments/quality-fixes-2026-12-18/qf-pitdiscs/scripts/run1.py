import numpy as np, torch, replay as r
w = r.window(); print('gains', r.gains(), w.frames[0]['beta'])
if not (r.G / 'out/blend7.npy').exists(): r.first_pass(w)
for name in ('plain', 'rule'):
    keep = []; raw = r.merge(w, r.weights(name == 'rule'), clamp=False, keep=keep)
    torch.save(keep, r.G / f'out/levels-{name}.pt'); np.save(r.G / f'out/raw-{name}.npy', raw.numpy())
    img = np.clip(raw.numpy(), np.load(r.G / 'out/lo.npy'), np.load(r.G / 'out/hi.npy'))
    u = r.upright(w, img); np.save(r.G / f'out/my-{name}.npy', u)
    if name == 'plain':
        d = np.abs(u - w.whole); print('replica against the whole render: middle place max %.3f p99.9 %.4f; at 300 px in max %.3f p99.9 %.4f' % (d[896:-896, 896:-896].max(), np.quantile(d[896:-896, 896:-896], .999), d[300:-300, 300:-300].max(), np.quantile(d[300:-300, 300:-300], .999)))
