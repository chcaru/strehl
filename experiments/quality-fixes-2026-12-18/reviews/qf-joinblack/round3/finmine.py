"""G. The head's own finish of both windows against the arrays that were judged; and card against processor with the rule on the scarab.   python -B finmine.py"""
import subprocess, shutil, tifffile
from lib3 import *
P='G:/strehl-work/qf-review-joinblack/bin/strehl-head.exe'; ONE={'STREHL_PYRAMID_ONE_EXPOSURE':'on'}; OFF={'STREHL_GLINT_LAYER':'off'}
with Hold('gpu','finish of the head'):
    for n,a,sw,ons in (('scarab','today',{},('card',)),('scarab','rule',ONE,('card','processor')),('scarab','rule, no layer',ONE|OFF,('card','processor')),('dragonfly','today',{},('card',)),('dragonfly','rule',ONE,('card',)),('dragonfly','rule, no layer',ONE|OFF,('card',))):
        for on in ons:
            out=R/'fin-tmp'; shutil.rmtree(out,ignore_errors=True)
            cmd=[P,'window',str(B/'store3'/n),'--on',on,'--finish','--measured',str(A/n/'numbers.json'),'--out',str(out),'--filled-by',head(n)['build'],'--camera','ILCE-7CR:100']+[z for k,v in sw.items() for z in ('--set',k+'='+v)]
            d=subprocess.run(cmd,env=env(STREHL_CACHE_DIR=str(R/'cache')),capture_output=True,text=True,errors='replace')
            if d.returncode: print(n,a,on,'exit',d.returncode,d.stderr[-600:],flush=True); continue
            f=json.loads((out/'fold.json').read_text())[on]['finished']['file']; v=tifffile.imread(out/f).astype('f4'); w=np.load(A/n/(SLUG[a]+'.npy'))
            print('%s | %s | %s: %d of %d values apart from the judged array, most %.3g'%(n,a,on,(v!=w).sum(),v.size,np.abs(v-w).max()),flush=True)
shutil.rmtree(R/'fin-tmp',ignore_errors=True)
