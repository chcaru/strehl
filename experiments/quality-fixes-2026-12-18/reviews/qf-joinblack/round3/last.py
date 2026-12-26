"""F. The warning when a window joined with `colour` is folded without the rule (and none with it); the drain probe twice more."""
import subprocess, shutil
from lib3 import *
P='G:/strehl-work/qf-review-joinblack/bin/strehl-head.exe'; K='G:/strehl-work/qf-joinblack/judge/store/scarab-colour'; b=json.loads(pathlib.Path(K,'window.json').read_bytes())['build']
with Hold('gpu','warning and drain'):
    for rule in ('off','on'):
        d=subprocess.run([P,'window',K,'--on','card','--set','STREHL_PYRAMID_ONE_EXPOSURE='+rule,'--filled-by',b,'--out',str(R/'fin-tmp')]+(['--camera','ILCE-7CR:100'] if rule=='on' else []),env=env(),capture_output=True,text=True,errors='replace'); print('rule',rule,'exit',d.returncode,[l for l in (d.stderr+d.stdout).splitlines() if 'WARNING' in l],flush=True)
    for i in range(2): d=subprocess.run(['G:/strehl-work/qf-review-joinblack/bin3/gpu-strehl_gpu.exe','probe_drain','--ignored'],env=env(),capture_output=True,text=True); print('drain',d.returncode,flush=True)
shutil.rmtree(R/'fin-tmp',ignore_errors=True)
