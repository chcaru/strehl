from an import *
import glob
for a in sorted(O.glob('*-c26.*')):
    b=O/a.name.replace('-c26.','-n.')
    if a.suffix=='.avif': print(a.name,sha(a),sha(b),'EQUAL' if sha(a)==sha(b) else 'DIFFERENT')
    else:
        x,y=tifffile.imread(a),tifffile.imread(b); d=(x!=y); print(a.name,x.shape,x.dtype,'bytes',sha(a)==sha(b),'pixels differing',int(d.any(-1).sum()))
