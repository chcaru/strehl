import numpy as np,cv2,sys
a=(np.load('hunt/planted.npy',mmap_mode='r')[...]>>8).astype('uint8'); H,W=a.shape[:2]
T=1200; out=[]
for j,y in enumerate(range(300,H-300,1160)):
    for i,x in enumerate(range(480,W-300,1160)):
        c=a[y:y+T,x:x+T]
        f=(c.max(2)>12).mean()
        if f<.012: continue
        b=np.full((c.shape[0]+26,c.shape[1]+26,3),40,'uint8'); b[26:,26:]=c
        for k in range(0,T,200):
            cv2.putText(b,str(x+k),(26+k,18),0,.5,(255,255,255),1,cv2.LINE_AA); cv2.line(b,(26+k,20),(26+k,26),(255,255,255),1)
            t=np.full((26,70,3),40,'uint8'); cv2.putText(t,str(y+k),(2,18),0,.5,(255,255,255),1,cv2.LINE_AA)
            t=cv2.rotate(t,cv2.ROTATE_90_COUNTERCLOCKWISE); h=min(70,b.shape[0]-26-k)
            if h==70: b[26+k:96+k,:26]=t
        cv2.imwrite(f'hunt/t-{j}{i}.jpg',b[...,::-1],[1,93]); out.append(f'{j}{i}:{x},{y} {f:.2f}')
print(len(out),out)
s=cv2.resize(a,(1839,2400),interpolation=cv2.INTER_AREA); cv2.imwrite('hunt/phone.jpg',s[...,::-1],[1,92])
