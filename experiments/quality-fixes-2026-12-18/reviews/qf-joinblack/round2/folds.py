"""Folds of the kept scarab windows (read only) under the card's lock: join and merge rule crossed, and which plane won.
    python -B folds.py <program> <name>:<window>:<rule on|off>:<card|processor|both>[:winner] ..."""
import sys, shutil
from hold import *
W={'today':'G:/strehl-work/qf-pitfit/judge/store/scarab','long':'G:/strehl-work/qf-joinblack/judge/store/scarab-long','colour':'G:/strehl-work/qf-joinblack/judge/store/scarab-colour'}
prog=sys.argv[1]
for a in sys.argv[2:]:
    name,win,rule,on,*more=a.split(':'); out=MINE/'r2/folds'/name
    if out.exists(): shutil.rmtree(out)
    out.parent.mkdir(exist_ok=True)
    import json
    by=json.loads((pathlib.Path(W[win])/'window.json').read_text()).get('build') or json.loads(open(pathlib.Path('G:/strehl-work/qf-joinblack/folds/scarab-colour/fold.json')).read())['filled_by']
    cmd=[prog,'window',W[win],'--set','STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast','--set','STREHL_PYRAMID_ONE_EXPOSURE='+rule,'--camera','ILCE-7CR:100','--on',on,'--filled-by',by[:16],'--out',str(out)]
    if rule=='off': cmd=[c for c in cmd if c not in ('--camera','ILCE-7CR:100')]
    if more: cmd.append('--winner')
    with Hold('gpu','window fold '+name):
        f,r=memory(); print(name,'free %.1f room %.1f'%(f,r),flush=True)
        assert f>14 and r>14
        d=subprocess.run(cmd,env=env(),capture_output=True); 
    said=d.stderr.decode('utf-8','replace'); print(name,'exit',d.returncode); print('\n'.join(l[:200] for l in said.splitlines()[-6:]),flush=True)
