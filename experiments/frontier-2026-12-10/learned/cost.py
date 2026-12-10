"""Cost of applying the network: milliseconds per megapixel.

  python cost.py <model.pt>

GPU float32 on 1024 px tiles with a 48 px apron (as lib.apply_net does), and CPU float32 with 8 threads on a
768 px tile. Also the multiply-adds per pixel, and whether two runs give the same bits.
"""
import sys
import time

import torch

import lib

torch.backends.cudnn.allow_tf32 = False
torch.backends.cuda.matmul.allow_tf32 = False
model, d = lib.load_model(sys.argv[1])
convs = [m for m in model.modules() if isinstance(m, torch.nn.Conv2d)]
macs = sum(m.in_channels * m.out_channels * 9 for m in convs)
print('%s: %d weights, %d convolutions, %.0f k multiply-adds per pixel' % (d['kind'], sum(p.numel() for p in model.parameters()), len(convs), macs / 1e3))
torch.manual_seed(3)
x = torch.rand(3, 2048, 3072, device=lib.DEV)
s = torch.full_like(x, 0.02)
rho = torch.ones_like(x[:1])
with torch.no_grad():
    z0 = lib.apply_net(model, x, s, rho)
    torch.cuda.synchronize()
    ts = []
    for _ in range(3):
        t0 = time.time()
        z = lib.apply_net(model, x, s, rho)
        torch.cuda.synchronize()
        ts.append(time.time() - t0)
    mp = x.shape[1] * x.shape[2] / 1e6
    print('GPU float32: %.1f ms/MP (best of 3; this card is shared with other work tonight); 61 MP: %.1f s; the same bits twice: %s'
          % (1000 * min(ts) / mp, min(ts) / mp * 61, bool((z == z0).all())))
    print('GPU memory at peak: %.2f GB' % (torch.cuda.max_memory_allocated() / 2 ** 30))
    torch.set_num_threads(8)
    mc = model.cpu()
    xc, sc = x[:, :768, :768].cpu(), s[:, :768, :768].cpu()
    t0 = time.time()
    zc = xc + sc * mc(torch.cat([xc / sc, torch.ones_like(xc[:1])], 0)[None])[0]
    dt = time.time() - t0
    mpc = 768 * 768 / 1e6
    print('CPU float32, 8 threads: %.0f ms/MP; 61 MP: %.0f s' % (1000 * dt / mpc, dt / mpc * 61))
    xg, sg = x[:, :768, :768], s[:, :768, :768]
    zg = (xg + sg * lib.load_model(sys.argv[1])[0](torch.cat([xg / sg, torch.ones_like(xg[:1])], 0)[None])[0]).cpu()
    print('CPU against GPU: largest difference %.2e of the noise sd' % float((zc - zg).abs().max() / 0.02))
