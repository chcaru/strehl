"""three places at full size: left eye, right eye, and the same place in the engine's own master"""
from pair import *
L,R=np.load(f'../m/{n}-L.npy'),np.load(f'../m/{n}-R.npy'); C=M[24:-24,60:-60]; out=[]
for x,y in ((560,330),(700,1000),(1180,1420)):
    c_=np.s_[y:y+400,x:x+400]; out.append(np.concatenate([cv2.copyMakeBorder(u8(tone(q[c_])),2,2,2,2,cv2.BORDER_CONSTANT) for q in (L,R,C)],1))
cv2.imwrite(f'../out/{n}-full-size.jpg',np.concatenate(out,0),[1,93])
