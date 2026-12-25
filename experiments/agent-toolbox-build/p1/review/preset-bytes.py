"""look(preset=) against the export command typed here with the same quarter turn, byte for byte and in every value.

Run from the root of the worktree, after heavy-2.py preset and with its environment.
"""
import sys,json,hashlib,pathlib,os; sys.path.insert(0,'scripts'); sys.path.insert(0,'experiments/agent-toolbox-build/p1/review')
sys.argv=['x']
import importlib.util
sp=importlib.util.spec_from_file_location('h2','experiments/agent-toolbox-build/p1/review/heavy-2.py'); h=importlib.util.module_from_spec(sp); sp.loader.exec_module(h)
from bench import photograph as ph
S,_=h.quiet(h.stack,'cyphogastra-night')
W,H=S.lying
print('plate of the bench:',ph.Frame(S).plate())
sha=lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()[:16]
with h.pace.held('review preset turned'):
    for tag,name,end in (('as','Web','.jpg'),('changed','Web','.jpg'),('added','Shop window','.tiff')):
        (h.WORK/f'turned-{tag}.plate').write_text(json.dumps({'format':1,'plate':ph.Frame(S).plate()}))
        f=h.typed(S,f'turned-{tag}',end,'--side-files','--export-presets',h.home()/f'library-{tag}.json','--preset',name)
        mine=sha(f); theirs=[(sha(q),q.name) for q in (h.home()/'photographs/cyphogastra-night').rglob('preset-*'+end)]
        print(tag,name,mine,'equal to the bench\'s file:',mine in [t for t,_ in theirs])
import cv2,numpy as np
rd=lambda f: cv2.imdecode(np.fromfile(f,np.uint8),cv2.IMREAD_UNCHANGED)
for t in ('as.jpg','changed.jpg','added.tiff'):
    a=rd(h.WORK/f'turned-{t}')
    for f in (h.home()/'photographs/cyphogastra-night').rglob('preset-*'+t[-4:]):
        b=rd(f)
        if a.shape==b.shape: print(t,a.shape,'values differ',int((a!=b).sum()),'of',a.size)
