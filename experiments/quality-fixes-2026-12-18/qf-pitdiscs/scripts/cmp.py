import numpy as np, replay as r
a=np.load(r.G/'out/plain.npz'); l=a['light']; m=np.load(r.G/'out/my-plain.npy'); d=m-l
print('wide max', np.abs(d).max(), [ (q, round(float(np.quantile(np.abs(d[::3,::3]),q)),4)) for q in (.5,.9,.99,.999)])
g=d[...,1]; b=np.abs(g[:2592//64*64,:2592//64*64]).reshape(40,64,40,64).mean((1,3)); print(np.round(b[::3,::3],2))
for k in range(7):
    c=np.load(r.G/f'out/blend{k}.npy'); c=np.rot90(c,1).repeat(2**(k+1),0).repeat(2**(k+1),1)[:2592,:2592]
    e=a['chosen'][k]/255.; print(k,'blend: mean mine %.4f engine %.4f, abs diff max %.3f mean %.5f'%(c.mean(), e.mean(), np.abs(c-e).max(), np.abs(c-e).mean()))
