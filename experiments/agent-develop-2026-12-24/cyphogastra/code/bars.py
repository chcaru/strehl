"""python bars.py ARM NAME : Strehl's own Develop at full size, upright, by the packaged command line. Run through locked.py. out/bar-NAME.tiff"""
import json, subprocess, sys, os, numpy as np, tifffile
R='G:/strehl-work/agent-develop-cyphogastra/'; CLI='C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe'
Z=dict(exposure=0.,contrast=0.,highlights=0.,shadows=0.,whites=0.,blacks=0.,vibrance=0.,saturation=0.,temperature=0.,tint=0.)
A={'untouched':{}, 'plain3':dict(exposure=3.,highlights=-100.,whites=-100.),
   'seen':dict(exposure=3.,highlights=-80.,whites=-40.,shadows=20.,contrast=20.,vibrance=20.),
   'seen-darker':dict(exposure=2.3,highlights=-80.,whites=-40.,shadows=10.,contrast=25.,vibrance=30.),
   'x-seen':dict(exposure=3.,highlights=-80.,whites=-40.,shadows=20.,contrast=20.,vibrance=20.),                 # the crossed capture: the same recipe, and one with less exposure
   'x-lower':dict(exposure=1.3,highlights=-80.,whites=-40.,shadows=20.,contrast=20.,vibrance=20.),
   'seen-held':dict(exposure=3.,highlights=-100.,whites=-80.,shadows=20.,contrast=20.,vibrance=30.)}
arm=sys.argv[1]
for n in sys.argv[2:]:
    r=dict(version=1,regions=[],hdr=dict(reference_white_nits=203.,peak_nits=1000.,quality=100,speed=6),spatial=[]); r['global']=Z|A[n]
    j=R+'bar/%s.json'%n; json.dump(r,open(j,'w'),indent=1); t=R+'bar/%s-side.tiff'%n
    if os.path.exists(t): os.remove(t)
    c=[CLI,'develop',R+'src/%s/master.tiff'%arm,'--recipe',j,'--seed-ground-key','--without-side-files','--out',t]
    p=subprocess.run(c,capture_output=True,text=True); print(n,p.returncode,(p.stdout+p.stderr)[-600:],flush=True)
    if p.returncode: continue
    a=np.ascontiguousarray(np.rot90(tifffile.imread(t),1)); print(a.shape,a.dtype); tifffile.imwrite(R+'bar/%s.tiff'%n,a,photometric='rgb'); os.remove(t)
