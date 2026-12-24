import re
s=open('code/pose.py').read().split("for box,m,_,_ in parts:")[0].replace("parts.append(","on=(poly(box,cut_,0)>.5)&(lum(src)>.0006); g=np.meshgrid(np.arange(sc.shape[1])*8,np.arange(sc.shape[0])*8); w=fetch((lum(src*m)>.0006).astype('f4'),box,mx,my,cv2.INTER_LINEAR); w8=w[::8,::8]>.5; q8=1/sc[:w8.shape[0],:w8.shape[1]][w8]; print(leg,'size of the moved pixels, 1/50/99 %',np.percentile(q8,(1,50,99)).round(2)); parts.append(")
exec(s)
