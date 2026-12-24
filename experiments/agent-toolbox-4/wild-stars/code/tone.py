import numpy as np, cv2
def tone(a,g):
    a=np.maximum(a*g,0); L=a.max(-1,keepdims=True); k=.45; f=np.where(L>k,k+(1-k)*(1-np.exp(-(L-k)/(1-k)/3.)),L)/np.maximum(L,1e-9); a=a*f; w=np.clip((L-1)/30,0,.85); a=a*(1-w)+w*a.max(-1,keepdims=True); return np.clip(a,0,1)**(1/2.2)
u8=lambda a:(255*np.clip(a,0,1)+.5).astype(np.uint8)
