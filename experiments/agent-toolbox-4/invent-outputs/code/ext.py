import json,numpy as np,sys
# copy a window's planes once, binned to plane pixels (2 x 2 sensor px), upright, as half floats
src='G:/strehl-work/tb3-window/store/'+sys.argv[1]; name=sys.argv[2]
j=json.load(open(src+'/window.json')); _,_,w,h=j['rect']; n=w*h
cols=[c for *_,c in j['sites']]
def bin3(p): return np.stack([p[[i for i,c in enumerate(cols) if c==k]].mean(0) for k in range(3)],-1)
out=np.lib.format.open_memmap(name+'-planes.npy','w+','f2',(len(j['frames']),w,h,3))
with open(src+'/planes.bin','rb') as f:
    for k,fr in enumerate(j['frames']):
        pl=[]
        for at,listed in fr['blocks'][:-1]:
            f.seek(at)
            if listed>n: p=np.fromfile(f,'<f4',n)
            else:
                p=np.fromfile(f,'<u2',n).astype('f4'); pos=np.fromfile(f,'<u4',listed); p[pos]=np.fromfile(f,'<f4',listed)
            pl.append(p.reshape(h,w))
        a=bin3(np.array(pl)); out[k]=np.rot90(a); 
        if k==0: print(a.min(),a.max(),np.median(a))
wh=np.fromfile(src+'/whole.f32','<f4').reshape(-1,h,w); np.save(name+'-whole.npy',np.rot90(bin3(wh)))
json.dump({'rect':j['rect'],'place':j['place'],'n':len(j['frames'])},open(name+'-win.json','w'))
print(name,out.shape)
