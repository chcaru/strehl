import json,sys,numpy as np,tifffile
from PIL import Image,ImageDraw
sys.path.insert(0,sys.argv[1])
from crop import show
# sheet.py scriptdir out gain n cols master json   : the n worst by score, 40 px at x6; gain is per crop if 0
_,_,out,gain,n,cols,mast,js=sys.argv
im=tifffile.imread(mast);L=sorted(json.load(open(js))['list'],key=lambda d:-d['score'])[:int(n)]
print([(d['x'],d['y'],d['score'],d['channel'],d['peak']) for d in L])
cells=[]
for d in L:
    x,y=d['x'],d['y'];c=im[max(0,y-20):y+20,max(0,x-20):x+20]
    g=float(gain) or 1/np.percentile(c.max(2),90)
    c=show(c,g);c=np.pad(c,((0,40-c.shape[0]),(0,40-c.shape[1]),(0,0)))
    cells.append(np.pad(c.repeat(6,0).repeat(6,1),((0,4),(0,4),(0,0)),constant_values=128))
k=int(cols)
while len(cells)%k: cells.append(np.zeros_like(cells[0]))
Image.fromarray(np.concatenate([np.concatenate(cells[i:i+k],1) for i in range(0,len(cells),k)],0)).save(out)
