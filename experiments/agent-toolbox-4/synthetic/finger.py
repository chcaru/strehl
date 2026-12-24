"""Is a drawn foot as near to the captured one as another captured foot is? A foot's fingerprint: lightness at 5/50/95 %, chroma, share of orange, and detail at five sizes."""
from lay import *
from scipy.ndimage import binary_erosion
def fp(l,within=None):
    b=body(l)
    if within is not None: b=b&within
    L=lab(l); C=np.hypot(L[...,1],L[...,2]); s=L[...,0]
    out=[*np.percentile(s[b],(5,50,95)),np.median(C[b]),100*((L[...,2]>30)&(L[...,1]>5))[b].mean()]
    p=s
    for k in (1,2,4,8,16):
        q=cv2.GaussianBlur(s,(0,0),k); out.append((p-q)[b].std()); p=q
    return np.array(out)
m=np.load('mid.npz'); f=np.load('front.npz'); H=(m['T']!=m['covered']).any(-1); H=cv2.morphologyEx(H.astype('u1'),cv2.MORPH_CLOSE,np.ones((31,31)))>0
P=lambda box,pts:(cut(box),poly(box,pts,0)>.5)
lm=P((420,3700,1300,5000),[(955,3984),(985,3982),(1015,3985),(1042,3976),(1051,3970),(1050,3988),(1036,4003),(1030,4030),(1034,4062),(1200,4080),(1200,4960),(440,4960),(440,4000),(900,3985)])
rm=P((4850,4200,6050,5400),[(5085,4388),(5110,4393),(5140,4386),(5168,4380),(5185,4380),(5215,4390),(6040,4390),(6040,5390),(5085,5390)])
rf=P((4550,800,5850,1500),[(4712,900),(4708,960),(4700,985),(4712,1000),(4745,1020),(4790,1052),(4830,1078),(4850,1120),(4850,1490),(5840,1490),(5840,810),(4712,810)])
hl=P((700,6050,1500,7350),[(700,6160),(1180,6165),(1230,6190),(1260,6250),(1260,7340),(710,7340)]); hr=P((4750,6050,5650,7050),[(4870,6262),(4930,6262),(5100,6200),(5640,6400),(5640,7040),(4870,7040)])
R={'right middle, captured':rm,'left middle, captured':lm,'right front, captured':rf,'left hind, captured':hl,'right hind, captured':hr,
 'right middle, drawn from the left':(m['joints+claw'],rm[1]),'right front, drawn from the middle':(f['rm'],rf[1]),
 'control: right middle blurred 2 px':(cv2.GaussianBlur(rm[0],(0,0),2),rm[1]),'control: half a stop up':(rm[0]*2**.5,rm[1])}
F={k:fp(*v) for k,v in R.items()}; sd=np.std([v for k,v in F.items() if 'captured' in k],axis=0)
print('%-38s'%'','L5 L50 L95 chroma orange% | detail 1 2 4 8 16')
for k,v in F.items(): print('%-38s'%k,v.round(1),'| from right middle %.2f from right front %.2f'%tuple(np.sqrt((((v-F[j])/sd)**2).mean()) for j in ('right middle, captured','right front, captured')))
