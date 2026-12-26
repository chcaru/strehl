"""Which plane won, size by size, today, round 1, round 2: how ragged is it inside glints and outside.
    python -B speckle.py"""
import json
from mine import *
from scipy import ndimage as nd
guard(); Q=pathlib.Path('G:/strehl-work/qf-review-joinblack/r2/folds'); lev=json.load(open(Q/'today-win/fold.json'))['levels']
light=np.fromfile(Q/'colour-win/light-processor.f32','<f4').reshape(12,900,1002)[1]; glint=nd.binary_dilation(light>15000,iterations=2)
for k in (0,1,2):
    ww,hh=lev[k]; g=glint[::2**k,::2**k][:hh,:ww]
    for n in ('today-win','long-win','colour-win'):
        w_=np.fromfile(Q/n/('winner-%d.i32'%k),'<i4').reshape(hh,ww); s=np.fromfile(Q/n/('share-%d.f32'%k),'<f4').reshape(hh,ww); m=nd.median_filter(w_,3); odd=abs(w_-m)>4
        print('size %d %-10s in and beside glints: winner over 4 planes from the middle of its 3 x 3 at %.1f %%, winner\'s share, middle %.2f | elsewhere %.1f %%, %.2f'%(k,n,100*odd[g].mean(),np.median(s[g]),100*odd[~g].mean(),np.median(s[~g])),flush=True)
