"""The scarab's window with the made hairs of run/glinthair.json in it, as store/glinthair. edit.py's own way of drawing a hair and of sealing; only the window and the length (60 px) differ.   python glinthair_edit.py"""
import json, cv2, numpy as np, edit as e, bench, shutil
P=json.load(open(e.S.parent/'run/glinthair.json')); A=json.load(open(e.S/'scarab/window.json')); e.A=A; e.N=A['rect'][2]*A['rect'][3]; d=e.S/'glinthair'; d.mkdir(); w=bench.Window(e.S/'scarab').wide; H=w.shape[:2]; frames=[]; at=0; E=200
with open(d/'planes.bin','wb') as out:
    for q,f in enumerate(A['frames']):
        p=w._read(q); hide=np.zeros((H[0]+2*E,H[1]+2*E),np.float32); glow=hide.copy()
        for s in P:
            R=abs(q-(s['plane']-s['nearer']))*1.0; g=np.arange(401)-200; yy,xx=np.meshgrid(g,g,indexing='ij'); u,v=yy*np.sin(s['angle'])+xx*np.cos(s['angle']),-yy*np.cos(s['angle'])+xx*np.sin(s['angle'])
            m=(np.clip(s['wide']/2-np.abs(v)+.5,0,1)*np.clip(30-np.abs(u)+.5,0,1)).astype(np.float32)
            if R>=.5: rr=int(R+2); gg=np.arange(2*rr+1)-rr; d_=np.clip(R-np.hypot(*np.meshgrid(gg,gg))+.5,0,1); m=cv2.filter2D(m,-1,(d_/d_.sum()).astype(np.float32),borderType=cv2.BORDER_CONSTANT)
            i,j=s['floor']; sl=np.s_[i-200+E:i+201+E,j-200+E:j+201+E]; hide[sl]+=m; glow[sl]+=m*s['light']
        hide,glow=(np.rot90(a[E:-E,E:-E],-w.turn) for a in (hide,glow)); clean=p; p=p.copy()
        for t,(dx,dy,c) in enumerate(A['sites']): a,b=hide[dy::2,dx::2],glow[dy::2,dx::2]*(.8,1.,.7)[c]; k=a>1e-4; x=p[t]*(1-a)+b; p[t]=np.where(k,np.maximum(np.round(x),0),p[t])
        ch=(p[1]!=clean[1])|(p[2]!=clean[2]); p[-1]=np.where(ch,np.maximum(clean[-1]+.1*(p[1]+p[2]-clean[1]-clean[2]),.5),p[-1]); blocks=[]
        for x in p: listed,b=e.pack(x.ravel()); out.write(b); blocks.append([at,listed,e.sha(b)]); at+=len(b)
        frames.append(f|{'blocks':blocks})
t=json.dumps(A|{'frames':frames}).encode(); (d/'window.json').write_bytes(t); (d/'window.sha256').write_text(e.sha(t)); shutil.copy(e.S/'scarab/whole.f32',d/'whole.f32'); print('drawn')
