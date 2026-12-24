"""Finished pictures: how many px differ between default and ring outside the layer's mask (and how much), and the same in the masters."""
import json,numpy as np,tifffile
S=json.load(open('subjects.json'))
for n in S:
    s=S[n]; d=json.load(open(s['dump']+'.json')); mask=np.kron(np.fromfile(s['dump']+'-mask.f32',np.float32).reshape(d['h'],d['w'])>0,np.ones((2,2),bool))
    a,b=tifffile.memmap(s['default']),tifffile.memmap(s['ring']); A,B=(tifffile.memmap(s['dev']%k) for k in ('default','ring'))
    o=u=O=0; mx=0; n8=0; nm=0
    for y in range(0,a.shape[0],512):
        m=mask[y:y+512]; x=(np.array(a[y:y+512]).view(np.uint32)!=np.array(b[y:y+512]).view(np.uint32)).any(-1); o+=(x&~m).sum(); u+=(x&m).sum()
        D=np.abs(np.array(A[y:y+512,:,:3]).astype(np.int32)-np.array(B[y:y+512,:,:3])).max(-1); O+=((D>0)&~m).sum(); mx=max(mx,int(D[~m].max(initial=0))); n8+=((D>8*257)&m).sum(); nm+=m.sum()
    print(n,'mask %.2f %%'%(100*nm/mask.size),'| master px differing outside',int(o),'inside',int(u),'| finished px differing outside',int(O),'largest there, of 255: %.2f'%(mx/257),'| finished px under the mask differing by over 8 of 255:',int(n8),flush=True)
