"""B. Four folds of disjoint planes of a kept window, the rule off and on: planes 0, 4, 8 .. and 2, 6, 10 .. have their own shorter exposure, 1, 5, 9 .. and 3, 7, 11 .. a borrowed one. Within each pair the planes lie alike to each other, so what the borrowed pair disagrees by over the own pair is the borrowing.
    python -B subset.py <scarab|dragonfly> <program>"""
import subprocess, hashlib, shutil
from lib3 import *
n,prog=sys.argv[1:]; K=B/'store3'/n; D=R/'subset'/n; D.mkdir(parents=True,exist_ok=True); h=head(n)
N=h['rect'][2]*h['rect'][3]; long=lambda l:4*N if l>N else 2*N+8*l
for r in range(4):                                                               # written before the lock is asked for
    E=D/str(r); E.mkdir(exist_ok=True); shutil.copyfile(K/'whole.f32',E/'whole.f32'); keep=[i for i,f in enumerate(h['frames']) if f['plane']%4==r]; q=dict(h); q['stack']=[h['stack'][i] for i in keep]; q['frames']=[]; at=0
    if (K/'map.txt').exists(): shutil.copyfile(K/'map.txt',E/'map.txt')
    with open(K/'planes.bin','rb') as f,open(E/'planes.bin','wb') as g:
        for i in keep:
            fr=dict(h['frames'][i]); b0=fr['blocks'][0][0]; m=sum(long(b[1]) for b in fr['blocks']); f.seek(b0); g.write(f.read(m)); fr['blocks']=[[b[0]-b0+at,b[1],b[2]] for b in fr['blocks']]; at+=m; q['frames'].append(fr)
    t=json.dumps(q,indent=1).encode(); (E/'window.json').write_bytes(t); (E/'window.sha256').write_text(hashlib.sha256(t).hexdigest())
with Hold('gpu','subset folds '+n):
    for r in range(4):
        for rule in ('off','on'):
            out=D/('fold-%d-%s'%(r,rule)); shutil.rmtree(out,ignore_errors=True)
            cmd=[prog,'window',str(D/str(r)),'--set','STREHL_PYRAMID_ONE_EXPOSURE='+rule,'--on','card','--filled-by',h['build'],'--out',str(out)]+(['--camera','ILCE-7CR:100'] if rule=='on' else [])
            d=subprocess.run(cmd,env=env(),capture_output=True,text=True,errors='replace'); print(n,r,rule,'exit',d.returncode,'' if d.returncode==0 else d.stderr[-700:],flush=True)
            for f in out.glob('chosen*'): f.unlink()
            if d.returncode: sys.exit(1)
for r in range(4): shutil.rmtree(D/str(r))
