import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench, numpy as np, pathlib, glob, cv2, tifffile
from bench import first_look, mix, pieces
W='G:/strehl-work/'; N=glob.glob(W+'qf-scarabglints/whole/green-scarab/hand-*/master.tiff')[0]; C=W+'qf-pitcard/whole/scarab-cure3/master.tiff'; M3=W+'qf-scarabglints/mixed-TRIAL-3/'
print(first_look(N,C,asked={'STREHL_PYRAMID_COARSE_EVIDENCE':'relative-contrast','STREHL_PYRAMID_ONE_EXPOSURE':'on','STREHL_SITE_LIFT_DETAIL':'whole','STREHL_GLINT_LAYER_CONSERVE':'3','STREHL_GLINT_LAYER_RING':'layer','STREHL_SITE_HITS':'reject'}),flush=True)
print(first_look(C),flush=True); print(first_look(M3),flush=True)
m=np.rot90(np.load(M3+'mask.npy'),1)
OUT=W+'tb-masters/trial-again'
k=mix(C,N,m,OUT); print(k,flush=True)
a,b=(tifffile.memmap(f,mode='r') for f in (k.file,M3+'master.tiff')); most=0;n=0
for y in range(0,len(a),512): d=np.abs(a[y:y+512]-b[y:y+512]).max(2); most=max(most,float(d.max())); n+=int((d>0).sum())
print('against the lane trial: px that differ',n,'most',most)
p=pieces(k,{'cure':C,'new':N,'mix':k.file},W+'tb-masters/sheets',most=120); print(p)
