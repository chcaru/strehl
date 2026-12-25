"""The first read, and today's merge with the haze rule on, nothing else (lane/run1.py without its plain merge)."""
import numpy as np, torch, replay as r
w=r.window(); r.first_pass(w); keep=[]; raw=r.merge(w,r.weights(True),clamp=False,keep=keep); torch.save(keep,r.G/'out/levels-rule.pt'); np.save(r.G/'out/raw-rule.npy',raw.numpy()); np.save(r.G/'out/my-rule.npy',r.upright(w,np.clip(raw.numpy(),np.load(r.G/'out/lo.npy'),np.load(r.G/'out/hi.npy'))))
