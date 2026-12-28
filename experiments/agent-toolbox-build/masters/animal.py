import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
"""The outline that lies in this repository, as the file is and as true and false: the share and the pieces on the edge of the lane's trial mask."""
import pathlib, cv2, numpy as np
R=pathlib.Path(__file__).resolve().parents[3] if (pathlib.Path(__file__).resolve().parents[3]/'scripts/bench').is_dir() else pathlib.Path('C:/strehl-scratch/impl/wt/tb-masters')
sys.path.insert(0,str(R/'scripts')); from bench import pieces
line=cv2.imread(str(R/'finishes/green-scarab-a2/chosen/outline.png'),0); m=np.rot90(np.load('G:/strehl-work/qf-scarabglints/mixed-TRIAL-3/mask.npy'),1)
for name,a in (('8 bits',line),('true and false',line>127)):
    p=pieces(m,animal=a); print(name,p.count,f'{p.of_animal:.3%}',sum(r['on edge'] for r in p.rows))
n=np.load('G:/strehl-work/tb-masters/try/out/master/mask.npy')
for name,a in (('8 bits',line),('true and false',line>127),('the first form took any px over 0',line>0)):
    p=pieces(n,animal=a,line=1/255); print('the newcomer\'s mask,',name,p.count,f'{p.of_animal:.3%}',sum(r['on edge'] for r in p.rows))
