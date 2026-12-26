"""The places of `list5.json` ({subject: [[x, y, word], ...]}) seen beside the plane that is sharpest there, 72 px at 3 times, and what every arm and every plane shows there (median green, DN, disc of 10 px).
    python -B eye5.py read       the planes: numbers, and the sharpest plane's light laid into a copy of the window (no program is started)
    python -B eye5.py sheets     from the finished arrays; columns: that plane, today, round 3, round 4, the rule with room alone; then the last three without the layer. Rows: as developed, 2 stops brighter"""
from lib5 import *
from blind5 import planes
from matrix4 import matrix
J=json.loads(pathlib.Path('list5.json').read_text()); A5=('today','rule','bounded','rule, no layer','bounded, no layer'); disc=np.hypot(*np.mgrid[-10:11,-10:11])<=10; H2=36; dd=np.hypot(*np.mgrid[-14:15,-14:15])<=14; Q=pathlib.Path('eye5.json'); slug=lambda a:a.replace(', ','-').replace(' ','-')
if sys.argv[1]=='read':
    out={}
    for n,P in J.items():
        x0,y0,w,h=frame(n); best=[(0,0,None)]*len(P); T=[]
        for q,o in planes(n):
            g=o[...,1]; row=[]
            for i,(x,y,_) in enumerate(P):
                X,Y=x-x0,y-y0; c=np.ascontiguousarray(g[Y-32:Y+33,X-32:X+33]).astype('f4'); s=c[22:43,22:43]; e=float(np.sqrt(np.mean((cv2.GaussianBlur(c,(0,0),1)-cv2.GaussianBlur(c,(0,0),4))[18:47,18:47][dd]**2))); row.append((q,np.median(s[disc]),(cv2.dilate(c,np.ones((9,9)))[22:43,22:43][disc]>14848).mean()))
                if e>best[i][0]: best[i]=(e,q,np.ascontiguousarray(o[Y-H2:Y+H2,X-H2:X+H2]).copy())
            T.append(row)
        T=np.array(T); M=matrix(n)[0].astype('f4'); lay=np.array(arm(n,'today'))
        for i,(x,y,word) in enumerate(P):
            X,Y=x-x0,y-y0; t=T[:,i]; e,q,c=best[i]; b=t[:,0]==q; lay[Y-H2:Y+H2,X-H2:X+H2]=c@M; out['%s %d,%d'%(n,x,y)]=int(q)
            print('%s %d,%d %s | sharpest plane %d: %d DN | least of all planes %d, most %d | planes with filled light: %d of %d | '%(n,x,y,word,q,t[b,1][0],t[:,1].min(),t[:,1].max(),(t[:,2]>.5).sum(),len(t))+', '.join('%s %d'%(a,np.median(np.ascontiguousarray(arm(n,a)[Y-10:Y+11,X-10:X+11,1])[disc])*14848) for a in A5),flush=True)
        np.save('lay5-%s.npy'%n,lay)
    Q.write_text(json.dumps(out))
else:
    K=json.loads(Q.read_text()); old=pathlib.Path('G:/strehl-work/qf-glintrule/fin'); C=('sharp','today','rule','bounded','roomy','rule, no layer','bounded, no layer','roomy, no layer')
    def pic(n,a,t):
        F=[R5/('dev-%s-%s-%s.npy'%(n,slug(a),t)),FIN/n/'seen'/('%s-%s.npy'%(slug(a),t)),old/n/'seen'/('%s-%s.npy'%(slug(a),t))]
        return next((np.load(f,mmap_mode='r') for f in F if f.exists()),None)
    for n,P in J.items():
        x0,y0,*_=frame(n); rows=[]; V={(a,t):pic(n,a,t) for a in C for t in ('as-developed','bright')}; print(n,'missing:',[k for k,v in V.items() if v is None])
        for x,y,word in P:
            X,Y=x-x0,y-y0; z=np.zeros((22,220*len(C),3),'u1'); [cv2.putText(z,k,(4+220*j,16),0,.42,(255,255,0),1,16) for j,k in enumerate(('%d,%d plane %d'%(x,y,K['%s %d,%d'%(n,x,y)]),'today','round 3','round 4','rule + room','round 3 no layer','round 4 no layer','rule + room no layer'))]; rows.append(z)
            for t in ('as-developed','bright'): rows.append(np.hstack([np.pad((np.zeros((72,72,3),'u1') if V[a,t] is None else np.asarray(V[a,t][Y-H2:Y+H2,X-H2:X+H2])).repeat(3,0).repeat(3,1),((0,4),(0,4),(0,0))) for a in C]))
        for k in range(0,len(rows),9): cv2.imwrite('eye5-%s-%d.png'%(n,k//9+1),np.vstack(rows[k:k+9])[...,::-1])
