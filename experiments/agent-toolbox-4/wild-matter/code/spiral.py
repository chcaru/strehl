from lib import *; from invert import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
m=np.load(D+'master.npy',mmap_mode='r'); G=np.load(D+'G4.npy')
def reg(x0,y0,x1,y1):
    a=np.array(m[y0:y1,x0:x1],np.float32)*DN; g=cv2.resize(G[y0//4:y1//4,x0//4:x1//4],(x1-x0,y1-y0)); c=cam(a-g); h,w=c.shape[0]//4,c.shape[1]//4
    return c[:h*4,:w*4].reshape(h,4,w,4,3).mean((1,3))
R=dict(R_big=(4100,3500,4650,5200),R_all=(3700,5200,5900,7600),R_stig=(5500,5800,5960,7700),L_low=(1400,4800,2700,7600),L_stig=(2700,5000,3500,7300),R_up=(3300,1700,3800,2600),sheet=(800,0,1800,2400),strip=(2600,2600,2850,3650))
if __name__=="__main__":
  fig,ax=plt.subplots(2,4,figsize=(28,15))
  for a,(k,r) in zip(ax.flat,R.items()):
      c=reg(*r); n=c.max(-1); s=(n>max(np.percentile(n,90),500)); p=c[s]; u,v=chroma(p); hb=a.hexbin(u,v,C=np.log2(n[s]),gridsize=160,extent=(-.45,.6,-.45,.45),cmap='viridis',reduce_C_function=len); 
      for f,col in ((Film(),'r'),(Film(th=np.radians(45)),'m')): a.plot(f.u[:500],f.v[:500],col,lw=1)
      f=Film()
      for d in range(140,640,20): a.text(f.u[d-120],f.v[d-120],str(d),fontsize=9,color='r')
      a.set_xlim(-.45,.6); a.set_ylim(-.45,.45); a.set_title(f'{k} {s.sum()} thr {max(np.percentile(n,90),500):.0f}')
  plt.tight_layout(); plt.savefig(O+'tmp/spiral.png',dpi=60)
