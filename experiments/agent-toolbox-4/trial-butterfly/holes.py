import tifffile,numpy as np,sys
m=tifffile.memmap('src/master.tiff',mode='r')
for f in sys.argv[1:]:
    a=tifffile.memmap(f,mode='r'); a=np.rot90(a,-1) if a.shape[0]>a.shape[1] else a; n=k=v=0; mx=np.iinfo(a.dtype).max; worst=[]
    for y in range(0,6336,352):
        M=np.asarray(m[y:y+352]).max(2); s=np.asarray(a[y:y+352]).max(2)/mx; h=(M>.3)&(s<.06); n+=h.sum(); v+=(M>.3).sum()
        if h.any(): i=np.unravel_index(np.where(h,M,0).argmax(),h.shape); worst.append((round(float(M[i]),1),int(6336*0+y+i[0]),int(9503-i[1])))
    print(f,'bright in the master (>0.3), under 6 % code in the picture:',n,'of',v,'; worst (light, x, y upright):',sorted(worst)[-2:])
