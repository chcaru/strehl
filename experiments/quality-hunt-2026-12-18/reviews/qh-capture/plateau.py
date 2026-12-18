import numpy as np, tifffile, sys
d=sys.argv[1]
dep=tifffile.imread(d+'/result.depth.tif'); r=np.rint(dep[0]).astype(int)
M=tifffile.memmap(d+'/master.tiff')
def vals(mask):
    ys,xs=np.nonzero(mask); out=[]
    for y,x in zip(ys,xs): out.append(np.asarray(M[y*16:(y+1)*16,x*16:(x+1)*16,:]).max(axis=2).ravel())
    return np.concatenate(out)
bins=np.geomspace(0.3,40,25)
for name,m in (('refused 6-7',(r==6)|(r==7)),('fused 4-5',(r>=4)&(r<=5)),('fused 8-9',(r>=8)&(r<=9)),('fused 2-3',(r>=2)&(r<=3))):
    v=vals(m); h,_=np.histogram(v,bins); print(name.ljust(12), v.size, ' '.join(f'{1e6*x/v.size:.0f}' for x in h))
print('bins', ' '.join(f'{b:.2g}' for b in bins))
