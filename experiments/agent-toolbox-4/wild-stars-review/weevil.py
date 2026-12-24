"""python weevil.py ROUND F NAME : the greens of one aperture of the weevil's series (single shots, record aperture-closeup.md), red and blue sites filled with the mean of their four green neighbours (no phase)."""
import sys, os, json, subprocess, numpy as np, rawpy
G='G:/strehl-work/tb4-review-stars/'; EXE='G:/strehl-work/tb3-stack-space/strehl-raw-archive.exe'; CAP=open(G+'m/dir-weevil.txt').read().strip()+'/'; H,W=6336,9504; r,f,n=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
m=json.load(open(CAP+'manifest.json')); L=sorted([q for q in m['raws'] if q['round']==r and q['f_set']==f],key=lambda q:q['position_read']); os.makedirs(G+'g/'+n,exist_ok=True); tmp=G+f'tmp/w{n}/'; os.makedirs(tmp,exist_ok=True)
for i,q in enumerate(L):
    s=q['file'] if q['file'].endswith('.straw') else q['file']+'.straw'; subprocess.run([EXE,'restore',CAP+s,'--output-dir',tmp],check=True,capture_output=True); p=tmp+os.path.basename(s)[:-6]
    with rawpy.imread(p) as R: a=R.raw_image_visible.copy()
    os.unlink(p); g=a[20:20+H,32:32+W].astype(np.float32)-512; e=np.pad(g,1,mode='reflect'); b=(e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/4; g[0::2,0::2]=b[0::2,0::2]; g[1::2,1::2]=b[1::2,1::2]; np.save(G+f'g/{n}/{i:03d}.npy',np.clip(np.rint(2*g),0,65535).astype(np.uint16))
print(n,len(L),'planes')
