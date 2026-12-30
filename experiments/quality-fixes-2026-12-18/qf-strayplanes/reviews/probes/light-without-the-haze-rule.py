import sys; sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pickle,pathlib,numpy as np,cv2
L={'without the haze rule':pickle.loads(pathlib.Path('G:/strehl-work/qf-mends2/clean/fold-plain.pkl').read_bytes())['light']}|{f'arm {k}':np.load(f'G:/strehl-work/qf-strayplanes/d1/arm-{k}.npz')['light'] for k in '12'}
g=lambda v:cv2.GaussianBlur(np.ascontiguousarray(v,np.float32),(0,0),3)
i,j=np.mgrid[-40:40,-40:40]; mid=np.hypot(i,j)<=8
for n,x,y in [('haze',5041,3535),('(ii)',4898,3593),('stump',4995,3649),('strip',4294,3641),('sliver',3914,3586),('(i)',4045,3560),('lot',3639,4559),('lot',4801,3186),('lot',3430,3051),('lot',3670,4760),('lot',4157,3274)]:
    s=np.s_[y-2856:y-2776,x-3368:x-3288]
    print(n,x,y,{k:np.median(g(v[s])[mid],0).round(1).tolist() for k,v in L.items()})
