"""The finish again, from a form's kept levels: python fin.py <window> <form> <diff> ..."""
import sys, numpy as np, torch, full
W, n = sys.argv[1:3]; s = full.Full(W); new, group, m = torch.load(s.D / f'pre-{n}.pt')
for d in sys.argv[3:]: v, t = s.finish(new, m, d, group); np.save(s.D / f'v-{n}-{d}.npy', s.upright(v).astype(np.float32))
