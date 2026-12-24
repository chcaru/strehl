"""Recipes for the review: his saved edits (p4, p6) or his usual develop, with areas drawn three ways."""
import json,os,numpy as np,cv2,tifffile,copy
W,H=1188,792
IN='G:/strehl-work/qf-review-keyarea/in/'; R='C:/strehl-scratch/impl/qf-review-keyarea/rec/'
MASTER={'p4':IN+'p4/master.tiff','p5':IN+'p5/master.tiff','p6':IN+'p6/master.tiff','dfly':'G:/strehl-work/qf-keyarea/in/dfly.tiff','stern':'G:/strehl-work/qf-glintring/out/both-sternB/master.tiff'}
usual=json.load(open('C:/strehl-scratch/impl/qf-keyarea/rec/dfly.json'))
base={k:json.load(open(IN+k+'/result.strehl-edits.json')) for k in ('p4','p5','p6')}; base['dfly']=usual
base['p4']['global'].update(contrast=20.,vibrance=50.,saturation=10.)   # his usual develop on his ground key
def lum(k):
    a=tifffile.imread(MASTER[k]); s=a.reshape(H,8,W,8,3).mean((1,3)); return s@np.array([.2126,.7152,.0722],np.float32)
def cross(k,thr,box,seed=1,grow=3.7):
    """the subject's own outline in `box`, grown by about 30 px with a hand's wobble of 20 to 40 px"""
    m=(cv2.GaussianBlur(lum(k),(0,0),1)>thr).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    n,l,s,_=cv2.connectedComponentsWithStats(m); m=(l==1+s[1:,4].argmax()).astype(np.uint8)
    b=np.zeros_like(m); x0,y0,x1,y1=box; b[y0:y1,x0:x1]=1
    f=cv2.resize(m,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST); d=cv2.distanceTransform(1-f,cv2.DIST_L2,5)/4
    rg=np.random.default_rng(seed); w=cv2.GaussianBlur(rg.normal(size=f.shape).astype(np.float32),(0,0),60); w/=np.abs(w).max()
    g=((d<=grow+w*1.25)&(cv2.resize(b,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)>0)).astype(np.uint8)
    c=max(cv2.findContours(g,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); c=cv2.approxPolyDP(c,2,True)[:,0]/4.
    print(k,'cross points',len(c)); return [tuple(p) for p in c]
A={'p4':[('inside','keep',[(912,275),(960,290),(990,330),(1000,400),(985,450),(940,500),(908,520),(900,400)]),
         ('cross','keep','p4x'),
         ('careless','keep',[(925,205),(1010,195),(1090,215),(1135,290),(1110,335),(1060,300),(960,280)]),],
   'dfly':[('inside','keep',[(330,270),(480,170),(700,115),(900,130),(1100,215),(1187,260),(1187,325),(1000,315),(870,325),(700,340),(500,385),(380,360)]),
         ('cross','keep',[(500,416),(395,458),(296,510),(240,560),(211,605),(209,640),(225,680),(255,708),(298,732),(350,745),(395,748),(480,743),(600,716),(600,560),(500,480)]),
         ('careless','keep',[(930,575),(1187,500),(1187,640),(1000,680),(700,760),(600,730),(800,650)])],
   'p6':[('inside','keep',[(70,130),(110,120),(165,150),(165,200),(120,232),(70,210)]),
         ('cross','keep','p6x'),
         ('careless','keep',[(1095,330),(1187,330),(1187,560),(1120,600),(1085,520)])]}
K=dict(kind='polygon')
def put(name,r,areas,relief=None,plate=None):
    r=copy.deepcopy(r); r['regions']=[]; ks=[]
    for i,(n,c,pts) in enumerate(areas):
        r['regions'].append(dict(id='region-%d'%(i+1),name=n,shape=dict(kind='polygon',points=[[min(max(x/W,0),1) if x<1187 else 1.0,min(max(y/H,0),1) if y<791 else 1.0] for x,y in pts]),feather=.4,enabled=True,adjustments={}))
        if c: ks.append(dict(region='region-%d'%(i+1),choice=c))
    json.dump(r,open(R+name+'.strehl-edits.json','w'))
    for ext,v in (('relief',dict(format=1,relief=relief) if relief else None),('key-areas',dict(format=1,areas=ks) if ks else None),('plate',dict(format=1,plate=plate) if plate else None)):
        p=R+name+'.strehl-%s.json'%ext
        if os.path.exists(p): os.remove(p)
        if v: json.dump(v,open(p,'w'))
if __name__=='__main__':
    X={'p4x':cross('p4',4e-3,(320,280,700,620)),'p6x':cross('p6',4e-3,(300,560,800,792))}
    import pickle
    for k in A: A[k]=[(n,c,X.get(p,p) if isinstance(p,str) else p) for n,c,p in A[k]]
    pickle.dump(A,open(R+'areas.pkl','wb'))
    plate=dict(min=[-0.05,0.02],max=[0.9,1.08],angle_deg=0.0,turns=1); tilt=dict(min=[-0.05,0.02],max=[0.9,1.08],angle_deg=7.0,turns=0)
    for k in A:
        for rel in (None,1.0):
            t='-r' if rel else ''
            none=[(n,None,p) for n,c,p in A[k]]
            put(k+'-bare'+t,base[k],[],rel); put(k+'-none'+t,base[k],none,rel); put(k+'-keep'+t,base[k],A[k],rel)
        put(k+'-none-p',base[k],none,1.0,plate); put(k+'-keep-p',base[k],A[k],1.0,plate)
        put(k+'-none-t',base[k],none,1.0,tilt); put(k+'-keep-t',base[k],A[k],1.0,tilt)
        off=copy.deepcopy(base[k]); off['backdrop']=None; off['ground_key_seeded']=True; put(k+'-off-r',off,none,1.0)
        im=cv2.imread('pic/ov-%s.png'%k)
        for n,c,p in A[k]: cv2.polylines(im,[np.array(p,np.float32).round().astype(np.int32)],True,(0,255,255),1,cv2.LINE_AA)
        cv2.imwrite('pic/area-%s.png'%k,im)
    put('p5-bare',base['p5'],[]); put('p5-bare-r',base['p5'],[],1.0)
