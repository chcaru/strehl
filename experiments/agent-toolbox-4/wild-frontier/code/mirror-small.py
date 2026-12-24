import numpy as np,cv2
W='G:/strehl-work/tb4-invent-outputs/work/';P='G:/strehl-work/tb4-invent-physics/m/'
D=np.load('depth4.npy');M=np.load('mask4.npy');H=np.load(P+'H4.npy');X=np.load(P+'X4.npy')
S=np.load(P+'fS.npy',mmap_mode='r');print(D.shape,M.shape,H.shape,X.shape,S.shape, D[M>.9].min(),D[M>.9].max(),np.percentile(D[M>.9],[1,10,50,90,99]))
S4=np.zeros(H.shape,'f4')
for y in range(0,9504,396):
    b=np.array(S[y:y+396]);S4[y//4:y//4+99]=cv2.resize(b,(1584,99),interpolation=cv2.INTER_AREA)
np.save('S4.npy',S4)
def t(a):
    a=np.clip(a/np.percentile(a[M>.9],99.5),0,1)**.45*255
    return cv2.resize(a.astype('u1'),None,fx=.4,fy=.4,interpolation=cv2.INTER_AREA)
d=np.where(M>.5,(D-D[M>.9].min())/np.ptp(D[M>.9]),0);d=cv2.resize((d*255).astype('u1'),None,fx=.4,fy=.4)
cv2.imwrite('see0.jpg',np.hstack([t(H)[...,::-1],t(X)[...,::-1],t(np.maximum(S4,0))[...,::-1],cv2.applyColorMap(d,cv2.COLORMAP_TURBO)]))
