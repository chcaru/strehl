import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, os, pathlib, re, subprocess, tempfile, time
import tifffile
Q=pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag'); H=pathlib.Path('G:/strehl-work/tb-review-p2b/w6'); P='G:/strehl-work/qf-waitlost/strehl-%s.exe'
RECIPE={'STREHL_PIXEL_SHIFT':'remosaic','STREHL_GLINT_LAYER_RING':'layer','STREHL_SITE_HITS':'reject','STREHL_PYRAMID_COARSE_EVIDENCE':'relative-contrast','STREHL_UI_PROGRESS':'1'}
stack=H/'short'; h=lambda b: hashlib.sha256(b).hexdigest()[:12]
def go(prog,fold,**plant):
    if Q.exists(): print('quiet flag: stopped'); sys.exit(75)
    with tempfile.TemporaryDirectory(dir=H) as d:
        env={k:v for k,v in os.environ.items() if not k.startswith(('STREHL_','PROBE_'))}|RECIPE|plant
        env|={'STREHL_GPU_FOLD':fold,'LOCALAPPDATA':d,'TEMP':d,'TMP':d,'STREHL_CACHE_DIR':d+'/cache','STREHL_WARPMAP':str(stack/'map.txt'),'STREHL_DECODE_THREADS':'4','STREHL_READ_AHEAD_MB':'2048','STREHL_PYRAMID_WORKERS':'2'}
        os.mkdir(d+'/o'); t=time.time()
        r=subprocess.run([P%prog,'stack',str(stack/'made'),'--merge','pyramid','--srgb','--out',d+'/o/photo.tiff','--linear-master',d+'/o/master.tiff'],env=env,capture_output=True,timeout=200)
        said=r.stderr.decode('utf-8','replace'); out=r.stdout.decode('utf-8','replace')
        px=[h(tifffile.imread(d+'/o/'+n).tobytes()) for n in ('photo.tiff','master.tiff')] if r.returncode==0 else ['STOPPED']
        ev=[(p.name[:40],p.stat().st_size,h(p.read_bytes())) for p in sorted(pathlib.Path(d,'o').rglob('*')) if p.is_file() and p.suffix!='.tiff']
        print(prog,fold,plant,f'{time.time()-t:.0f}s exit',r.returncode,*px,flush=True)
        for e in ev: print('    file',*e)
        sup=[l for l in (said+out).splitlines() if 'gate-support' in l or 'admission' in l]; print('    lines about maps:',len(sup),h('\n'.join(sup).encode()))
        for l in said.splitlines():
            if re.match(r'\s*(gpu lost|gpu device|probe |evidence file|Error|GPU fold|fold  )',l): print('    ',l.strip()[:170],flush=True)
for a in [('base','on'),('new','on'),('base','off'),('new','off')]: go(*a)
go('planted','on',PROBE_MAPS='3'); go('planted','on',PROBE_MAPS='3',PROBE_BARE='1'); go('planted','on',PROBE_UPLOAD='5'); go('planted','on',PROBE_UPLOAD='5',PROBE_BARE='1')
