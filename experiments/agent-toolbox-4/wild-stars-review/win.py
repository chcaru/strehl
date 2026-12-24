"""python win.py KEPT NAME [c ...] : a kept window's placed planes of the named colours (r g b), own reader of the store's file format (its README and reader's layout: u16 with a list of f32 exceptions, or f32)."""
import sys, json, numpy as np
G='G:/strehl-work/tb4-review-stars/m/'
def main(kept,name,cols):
    d='G:/strehl-work/tb3-window/store/'+kept+'/'; a=json.load(open(d+'window.json')); _,_,w,h=a['rect']; n=w*h; F=a['frames']; f=open(d+'planes.bin','rb')
    out={c:np.lib.format.open_memmap(G+f'{name}-{c}.npy','w+',np.float32,(len(F),2*h,2*w)) for c in cols}
    for k,fr in enumerate(F):
        for (dx,dy,c),b in zip(a['sites'],fr['blocks']):
            c='rgb'[c]
            if c not in out: continue
            at,ls=b[:2]; f.seek(at); q=f.read(4*n if ls>n else 2*n+8*ls)
            if ls>n: p=np.frombuffer(q,'<f4')
            else: p=np.frombuffer(q,'<u2',n).astype(np.float32); p[np.frombuffer(q,'<u4',ls,2*n)]=np.frombuffer(q,'<f4',ls,2*n+4*ls)
            out[c][k,dy::2,dx::2]=p.reshape(h,w)
    print(name,len(F),2*h,2*w)
main(sys.argv[1],sys.argv[2],sys.argv[3:])
