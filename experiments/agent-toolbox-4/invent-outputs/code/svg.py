import numpy as np,cv2
from skimage import measure
# the centre line of every plane as one path: for a plotter, a laser or an engraver
D=np.load('eng-parts.npz.npy')[::2,::2,0]
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(1584,2376),interpolation=cv2.INTER_AREA)>100
D=np.where(A,D,np.nan); out=[];n=pts=0; mm=0.; S=300/1980.          # 300 mm high sheet of 1980 quarter-size px
for k in range(34,163):
    d=''
    for c in measure.find_contours(D,k):
        L=np.hypot(*np.diff(c,axis=0).T).sum()
        if L<14: continue
        c=measure.approximate_polygon(c,.12); mm+=L*S; n+=1; pts+=len(c)
        d+='M'+'L'.join('%.2f %.2f'%((x-12)*S,(y-220)*S) for y,x in c)
    out.append('<path id="plane-%d" d="%s"/>'%(k,d))
s='<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="300mm" viewBox="0 0 240 300"><rect width="240" height="300" fill="#000"/><g fill="none" stroke="#fff" stroke-width=".1">'+'\n'.join(out)+'</g></svg>'
open('../stack-of-lines.svg','w').write(s); print(len(out),'planes',n,'lines',pts,'points',round(mm/1000,1),'m of line',len(s)/1e6,'MB')
