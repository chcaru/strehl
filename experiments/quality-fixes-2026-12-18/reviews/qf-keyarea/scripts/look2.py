from seam import *
def z(v,st,n=4):
    h=v.shape[0]//2; w=200//n; return shown(v[h-w:h+w,h-w:h+w],st).resize((400,400),Image.NEAREST)
def sheet3(name,k,N,K,F,pts):
    rows=[]
    for x,y in pts:
        a=np.s_[y-200:y+200,x-200:x+200]
        rows.append([('key alone, x %d y %d'%(x-200,y-200),shown(N[a],0)),('key alone +3',shown(N[a],3)),('Keep, as exported',shown(K[a],0)),('Keep +3',shown(K[a],3)),('Keep x4 +3',z(K[a],3)),('key off x4 +3',z(F[a],3))])
    sheet(name,rows)
if __name__=='__main__':
    N,K,C,F=rd('stern-none'),rd('stern-keep'),rd('stern-careless'),rd('stern-off')
    B=((N==0).all(-1)&(K>0).any(-1)).astype(np.float32); q=cv2.boxFilter(B,-1,(301,301)); q[:200]=q[-200:]=0; q[:,:200]=q[:,-200:]=0; P=[]
    for i in range(3):
        y,x=np.unravel_index(q.argmax(),q.shape); P.append((int(x),int(y))); q[max(0,y-500):y+500,max(0,x-500):x+500]=0
    print(P); sheet3('stern-inside.png','stern',N,K,F,P)
    f=lambda v:cv2.resize(v[800:5700,5200:9000],None,fx=.1,fy=.1,interpolation=cv2.INTER_AREA)
    def im(v): return shown(f(v),2).resize((380,490))
    sheet('stern-overview.png',[[('key alone',im(N)),('Keep inside',im(K)),('Keep careless',im(C)),('key off',im(F))]])
