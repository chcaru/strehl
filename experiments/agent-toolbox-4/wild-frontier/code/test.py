import re,sys,numpy as np,cv2
sys.path.insert(0,'G:/strehl-work/tb4-wild-frontier/code')
from holo import *
from scipy.spatial import cKDTree
SW,SH=200.,270.
def svg(G,b,fn,dots=()):
    w={.3:.03,.6:.06,1.:.1}
    with open(fn,'w') as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW}mm" height="{SH}mm" viewBox="0 0 {SW} {SH}"><title>Grooves: turn a sheet, see the animal at its depth. Lamp 45 degrees above, 1.2 m off; eye 60 cm.</title>\n<rect width="{SW}" height="{SH}" fill="#000"/>\n<g fill="none" stroke="#cfd6dd" stroke-linecap="round">\n')
        for v in (.3,.6,1.):
            f.write(f'<g id="pressure-{v}" stroke-width="{w[v]}">\n')
            for g in G[b==v]:
                p=np.c_[SW/2+g[:,0],SH/2-g[:,1]]; f.write('<path d="M'+' '.join(f'{x:.3f},{y:.3f}' for x,y in p)+'"/>\n')
            f.write('</g>\n')
        f.write('</g></svg>\n')
def read(fn):
    out=[]
    for m in re.finditer(r'<path d="M([^"]+)"',open(fn).read()):
        a=np.array([[float(v) for v in p.split(',')] for p in m[1].split()]); out.append(np.c_[a[:,0]-SW/2,SH/2-a[:,1]])
    return np.array(out)
def see(G,phi=0.,L=LAMP,ipd=64.):
    c=eye(phi); s=np.array([np.cos(phi),0,-np.sin(phi)])*ipd/2
    El,Er=c-s,c+s; gl,o1,_=glints(G,El,L); gr,o2,_=glints(G,Er,L); p,gap=triangulate(gl,gr,El,Er); ok=o1&o2; return p,gap,ok
if __name__=='__main__':
    z=np.load('points.npz'); P=np.c_[z['X'],z['Y'],z['d']]; b=z['b']; G=np.load('G.npy')
    o=np.concatenate([np.nonzero(b==v)[0] for v in (.3,.6,1.)])
    svg(G,b,'../grooves.svg'); R=read('../grooves.svg'); Q=P[o]; print('read back',R.shape)
    rep=lambda n,p,ok,q:print(f"{n:34s} seen {ok.mean()*100:5.1f}%  depth error median {np.median(np.abs(-p[ok,2]-q[ok,2])):.2f} mm, 95th {np.percentile(np.abs(-p[ok,2]-q[ok,2]),95):.2f};  slope {np.polyfit(q[ok,2],-p[ok,2],1)[0]:.2f} r {np.corrcoef(q[ok,2],-p[ok,2])[0,1]:.3f};  sideways {np.median(np.abs(p[ok,0]-q[ok,0])):.2f} up {np.median(p[ok,1]-q[ok,1]):.2f} mm")
    for deg in (0,6,12,15):
        p,gap,ok=see(R,np.radians(deg)); rep(f'two eyes at {deg} degrees',p,ok,Q); print('    rays miss each other by, median, 95th mm',np.percentile(gap[ok],[50,95]).round(2))
    for el in (30,60): 
        p,gap,ok=see(R,0,1200*np.array([0,np.sin(np.radians(el)),np.cos(np.radians(el))])); rep(f'lamp at {el} degrees, not 45',p,ok,Q)
    for si in (5,10,20):
        a=np.radians(si); p,gap,ok=see(R,0,1200*np.array([np.sin(a),np.cos(a)*.7071,np.cos(a)*.7071]))
        if ok.mean()>.01: rep(f'lamp {si} degrees to the side',p,ok,Q)
        else: print(f'lamp {si} degrees to the side: dark, {ok.mean()*100:.1f}% seen')
    # control: each groove bent for another point's depth
    pr=np.random.default_rng(1).permutation(len(P)); S=P.copy();S[:,2]=P[pr,2]; p,gap,ok=see(grooves(S)); rep('CONTROL: depths dealt out by chance',p,ok,P)
    # coverage
    s=20; A={}
    for tool in (.05,.10):
        im=np.zeros((int(SH*s),int(SW*s)),'u1')
        cv2.polylines(im,[((np.c_[SW/2+g[:,0],SH/2-g[:,1]])*s*16).astype(np.int32) for g in R],False,255,max(1,int(round(tool*s))),cv2.LINE_8,4)
        c=cv2.blur((im>0).astype('f4'),(5*s,5*s))[::s,::s]; print('tool',tool,'mm: share of the sheet cut, inside the drawing median, worst',np.median(c[c>.02]).round(2),c.max().round(2))
    # could a compass do it? the best circle through each groove
    dev=[];rad=[]
    for g in G[::9]:
        M=np.c_[2*g,np.ones(len(g))]; s1=np.linalg.lstsq(M,(g**2).sum(1),rcond=None)[0]; r=np.sqrt(s1[2]+s1[0]**2+s1[1]**2); dev.append(np.abs(np.hypot(*(g-s1[:2]).T)-r).max()); rad.append(r)
    print('circle: worst miss of a groove, median/95th mm',np.percentile(dev,[50,95]).round(3),'radius over depth',np.median(np.array(rad)/P[::9,2]).round(3))
