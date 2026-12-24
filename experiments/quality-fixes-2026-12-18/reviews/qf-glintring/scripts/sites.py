"""Glints to look at: local maxima of the default's and the ring's master (9 px, over 8 times the body level, over 0.02), under the
layer's mask, crowded ones too (the author kept only those alone, about a tenth). Union within 4 px; most drawn at random.
    python sites.py <subject> <most>"""
import json, sys
import numpy as np, tifffile
from scipy import ndimage as nd
G='G:/strehl-work/qf-review-glintring/'
def peaks(f):
    p=np.nan_to_num(np.array(tifffile.memmap(f)[...,:3])).max(-1)
    H,W=p.shape[0]//32,p.shape[1]//32
    b=np.median(p[:H*32,:W*32].reshape(H,32,W,32).swapaxes(1,2).reshape(H,W,-1),-1)
    b=np.kron(nd.maximum_filter(b,3),np.ones((32,32),np.float32)); p=p[:H*32,:W*32]
    return (p==nd.maximum_filter(p,9))&(p>8*np.maximum(b,1e-3))&(p>.02), p
if __name__=='__main__':
    name,most=sys.argv[1],int(sys.argv[2])
    s=json.load(open('C:/strehl-scratch/impl/qf-review-glintring/subjects.json'))[name]
    d=json.load(open(s['dump']+'.json')); mask=np.fromfile(s['dump']+'-mask.f32',np.float32).reshape(d['h'],d['w'])
    up=np.kron(mask>0,np.ones((2,2),bool))
    kd,pd=peaks(s['default']); kr,pr=peaks(s['ring']); up=up[:kd.shape[0],:kd.shape[1]]
    kd&=up; kr&=up
    new=kr&~nd.maximum_filter(kd,9); gone=kd&~nd.maximum_filter(kr,9)
    k=kd|new
    e=45; k[:e]=k[-e:]=False; k[:,:e]=k[:,-e:]=False
    y,x=np.nonzero(k); g=np.random.default_rng(11); r=g.permutation(len(y))[:most]; o=np.nonzero((new|gone)[y,x])[0]; o=g.permutation(o)[:500]; drawn=np.zeros(len(y),bool); drawn[r]=True; i=np.union1d(r,o)
    np.savez(G+'sites-%s.npz'%name,x=x[i],y=y[i],drawn=drawn[i],only_ring=new[y[i],x[i]],only_default=gone[y[i],x[i]])
    print(name,'default',int(kd.sum()),'ring',int(kr.sum()),'only in the ring',int(new.sum()),'only in the default',int(gone.sum()),'drawn',len(i))
