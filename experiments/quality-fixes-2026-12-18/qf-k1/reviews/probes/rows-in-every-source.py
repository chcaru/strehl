"""The four rows in every finished source, against the shots pieced together: how pink, and how high the round pieces stand. A look by its reader; it asks no measure of the lane and moves no bar."""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile
AT=(3328,2816)
S={}
for n,f in(('second file','G:/strehl-work/finals-2026-12-26-second-read/sternocera-b-deep.tiff'),('chosen file','G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff')):
    with tifffile.TiffFile(f) as t:
        p=t.pages[0]; S[n]=(np.memmap(f,p.dtype.newbyteorder(t.byteorder),'r',p.dataoffsets[0],p.shape),(0,0))
D='G:/strehl-work/qf-strayplanes/d1/free-%s.npy'; K='G:/strehl-work/qf-k1/p3/free-%s.npy'
for n,f in(('arm 1 (2, no)',D%1),('arm 2 (2, yes)',D%2),('arm 4 (1, no)',K%4),('arm 3 (1, yes)',K%3),('shots one','G:/strehl-work/qf-mends2/edges-whole-2/rim-shot-one.npy'),('shots two','G:/strehl-work/qf-mends2/edges-whole-2/rim-shot-two.npy')):
    S[n]=(np.load(f,mmap_mode='r'),AT)
def cut(n,x,y,r=80):
    v,c=S[n]; return np.asarray(v[y-c[1]-r:y-c[1]+r,x-c[0]-r:x-c[0]+r,:3],np.float32)/257
i,j=np.mgrid[-80:80,-80:80]; r=np.hypot(i,j)
print('ROW 1: px within 25 px where the mean of red and blue is over green by 30, by 50 steps; the middle colour of the 14 x 20 box')
for n in S:
    v=cut(n,5274,3954); p=(v[...,0]+v[...,2])/2-v[...,1]
    print('  ',n.ljust(16),int(((p>30)&(r<=25)).sum()),int(((p>50)&(r<=25)).sum()),np.median(v[(abs(j-4)<=7)&(abs(i)<=10)],0).round(0).tolist())
print('ROW 3: middle light, steps, within 10 px and in the ring 20 to 28 px, red green blue; and the difference')
for n in S:
    v=cut(n,4539,3147); a,b=np.median(v[r<=10],0),np.median(v[(r>=20)&(r<=28)],0); print('  ',n.ljust(16),a.round(1).tolist(),b.round(1).tolist(),(a-b).round(1).tolist())
# row 6: round the glint near 3618,3520; the readers' edge from about (60,82) over (100,80) to (120,130) of the card
print('ROW 6: light above the glint, columns 85 to 110 of the card, by rows of the card; mean of the three colours, green less the mean of red and blue')
for n in S:
    v=cut(n,3618,3520); q=v[:, 65:91]; m=np.median(q.reshape(160,-1,3),1); m=cv2.blur(m,(1,3))
    print('  ',n.ljust(16),[ (int(k+20),round(float(m[k].mean()),1),round(float(m[k,1]-(m[k,0]+m[k,2])/2),1)) for k in range(44,84,5)])
print('ROW 5: light right of the glint, rows 80 to 125 of the card, by columns of the card')
for n in S:
    v=cut(n,3644,3802); q=v[60:106]; m=np.median(q,0); m=cv2.blur(m,(1,3))
    print('  ',n.ljust(16),[ (int(k+20),round(float(m[k].mean()),1),round(float(m[k,1]-(m[k,0]+m[k,2])/2),1)) for k in range(72,104,4)])

print('THE SECOND PINK SPOT, 3981, 3614: px within 12 px over 30, over 50 steps, and the strongest')
for n in S:
    v=cut(n,3981,3614); q=(v[...,0]+v[...,2])/2-v[...,1]; m=r<=12; print('  ',n.ljust(16),int(((q>30)&m).sum()),int(((q>50)&m).sum()),round(float(q[m].max())))
print('THE EDGE OF THE HALOS: the greatest fall of the mean light over 5 px, steps, rows 6 and 5')
for n in S:
    v=cut(n,3618,3520); m=cv2.blur(np.median(v[:,65:91].reshape(160,-1,3),1).mean(1),(1,3))[:,0]; a=max(float(m[k+5]-m[k]) for k in range(44,64))
    v=cut(n,3644,3802); m=cv2.blur(np.median(v[60:106],0).mean(1),(1,3))[:,0]; b=max(float(m[k]-m[k+5]) for k in range(82,100))
    print('  ',n.ljust(16),round(a,1),round(b,1))
