"""Candidate 24's Print of the session's folder (areas file present, Relief 1) against this build without the areas file, Relief kept."""
from common import *
B=G/'session'; run=B/'runs'/RUN['dragonfly']; old=B/'exports24'/'dragonfly-result-Print.tiff'
src=open('session.py',encoding='utf-8').read(); i=src.index('def date(p)'); exec(src[i:src.index('with held(')])
print('side files:',sorted(p.name for p in run.iterdir() if 'strehl' in p.name))
bare=B/'bare'; shutil.rmtree(bare,ignore_errors=True); bare.mkdir()
for p in run.iterdir():
    if p.is_file() and p.name.startswith('result.strehl') and 'key-areas' not in p.name: shutil.copyfile(p,bare/p.name)
presets=sorted((G/'state').glob('new-*/cat/export-presets.json'),key=lambda p:p.stat().st_mtime)
presets=[p for p in presets if any(q['enabled'] for q in json.loads(p.read_text(encoding='utf-8'))['presets'])][-1]
off=-time.timezone
with held('check24'):
    for exe,name in ((S/'new-cli.exe','new'),(C24/'strehl-cli.exe','c24')):
        out=B/f'bare-{name}.tiff'; out.unlink(missing_ok=True)
        r=subprocess.run([str(exe),'develop',str(run/'master.tiff'),'--recipe',str(bare/'result.strehl-edits.json'),'--side-files','--out',str(out),'--export-presets',str(presets),'--preset','Print','--date-time',date(old),'--utc-offset-minutes',str(off//60)],env=ENV,capture_output=True,text=True,creationflags=0x4000)
        print(name,'exit',r.returncode,r.stderr[-300:] if r.returncode else ''); 
        if out.exists(): print('  equals candidate 24\'s desktop file:',sha(out)==sha(old),sha(out)[:16],sha(old)[:16])
import tifffile, numpy as np
a,b=tifffile.imread(old),tifffile.imread(B/'bare-new.tiff'); print('pixels equal:',a.shape==b.shape and np.array_equal(a,b))
