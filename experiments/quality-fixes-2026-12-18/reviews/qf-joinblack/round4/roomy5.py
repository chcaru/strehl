"""The arm that no value gives: round 3's rule with the room under the weights' ceiling and WITHOUT the bound in filled light ("roomy"). A build of this review: cf3167b90 with one line changed (`OneExposure::rules()` true for every form), asked for with STREHL_PYRAMID_ONE_EXPOSURE=room. First `on` by the same build against the author's array of round 3: 0 values may differ.
Lays its arrays into r5/fin beside links to the author's, for lib5 with R5FIN=1.
    python -B roomy5.py <subject> ...  |  seen"""
from lib5 import *
import shutil, tifffile
E='G:/strehl-work/qf-review-joinblack/bin/strehl-roomy.exe'; NEW=R5/'fin'
def finish(n,sets):
    out=R5/'roomy-run'; shutil.rmtree(out,ignore_errors=True)
    cmd=[E,'window',str(B/'store3'/n),'--on','card','--finish','--measured',str(FIN/n/'numbers.json'),'--out',str(out),'--filled-by',head(n)['build'],'--camera','ILCE-7CR:100']+[z for k,v in sets.items() for z in ('--set',k+'='+v)]
    e={k:v for k,v in os.environ.items() if not k.upper().startswith('STREHL_')}|{'STREHL_CACHE_DIR':str(R5/'cache'),'STREHL_DECODE_THREADS':'4','STREHL_READ_AHEAD_MB':'2048','STREHL_PYRAMID_WORKERS':'2','LOCALAPPDATA':str(R5/'local'),'TEMP':str(R5/'local'),'TMP':str(R5/'local')}; (R5/'local').mkdir(exist_ok=True)
    p=subprocess.run(cmd,env=e,capture_output=True,text=True,errors='replace'); assert p.returncode==0,p.stderr[-1500:]
    a=tifffile.imread(out/json.loads((out/'fold.json').read_text())['card']['finished']['file']).astype('f4'); shutil.rmtree(out); return a
X='STREHL_PYRAMID_ONE_EXPOSURE'; OFF={'STREHL_GLINT_LAYER':'off'}
if sys.argv[1]!='seen':
    for n in sys.argv[1:]:
        (NEW/n/'seen').mkdir(parents=True,exist_ok=True)
        for f in [*(FIN/n).glob('*.npy'),*(FIN/n/'seen').glob('*.npy')]:
            t=NEW/n/f.relative_to(FIN/n)
            if not t.exists(): os.link(f,t)
        with Card('the rule with room, '+n):
            a=finish(n,{X:'on'}); print(n,'on by this build against round 3:',(a!=np.load(FIN/n/'rule.npy',mmap_mode='r')).sum(),'values differ',flush=True)
            for name,s in (('roomy',{X:'room'}),('roomy-no-layer',{X:'room'}|OFF)): a=finish(n,s); np.save(NEW/n/(name+'.npy'),a); print(n,name,'against round 3:',(a!=np.load(FIN/n/('rule'+name[5:]+'.npy'),mmap_mode='r')).sum(),'values differ',flush=True)
else:
    with Card('develop of finished windows, by the toolbox'):
        for n in ('dragonfly','beetle','scarab'):
            S=photograph(n); x0,y0,w,h=frame(n)
            for a,f in (('roomy',NEW/n/'roomy.npy'),('roomy-no-layer',NEW/n/'roomy-no-layer.npy'),('sharp',R5/('lay5-%s.npy'%n))):
                v=np.load(f); v=v if a=='sharp' else np.ascontiguousarray(np.rot90(v))
                for t in ('as-developed','bright'):
                    p=drawn(S,x0,y0,v,(x0,y0,w,h),tones(n)[t]); np.save(R5/('dev-%s-%s-%s.npy'%(n,a,t)),p); print(n,a,t,flush=True)
                    if t=='as-developed' and a!='sharp': np.save(NEW/n/'seen'/(a+'-as-developed.npy'),p)
