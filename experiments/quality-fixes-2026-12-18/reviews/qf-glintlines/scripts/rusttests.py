import subprocess, os, glob, re, collections
G='G:/strehl-work/qf-review-glintlines'; D=G+'/target/release/deps'; C='C:/strehl-scratch/impl/wt/qf-review-glintlines/crates/strehl-cli'
e={k:v for k,v in os.environ.items() if not k.upper().startswith('STREHL_')}|dict(STREHL_CAPTURES=G+'/no-such',STREHL_FOURSHOT_CAPTURES=G+'/no-such',CARGO_MANIFEST_DIR=C,LOCALAPPDATA=G+'/local',TEMP=G+'/temp',TMP=G+'/temp')
def go(t,*a):
    r=subprocess.run([glob.glob(f'{D}/{t}-*.exe')[0],*a],cwd=C,env=e,capture_output=True,text=True,errors='replace'); return r.returncode,r.stdout+r.stderr

import sys
def show(t, *a):
    c, s = go(t, *a); print('==', t, *a, 'exit', c, re.findall(r'test result.*', s), flush=True); print('\n'.join(l for l in s.splitlines() if 'FAILED' in l and l.startswith('test ') or 'panicked' in l), flush=True); return s
print(*[l for l in show('pits_whole', '--test-threads', '4').splitlines() if l.startswith('test ')], sep='\n')
print(*[l for l in show('pits_whole', '--ignored', '--nocapture', '--test-threads', '1').splitlines() if 'deepest' in l or l.startswith('test ')], sep='\n')
s = show('strehl_cli'); s = show('strehl_cli', 'glint', '--nocapture'); print('\n'.join(l for l in s.splitlines() if 'false ring' in l))
C = 'C:/strehl-scratch/impl/wt/qf-review-glintlines/crates/strehl-gpu'
for f in sorted(q for q in {q.rsplit('-', 1)[0].replace('\\', '/').split('/')[-1] for q in open(G+'/log/gpu-build.log', encoding='utf8').read().split() if q.strip('()').endswith('.exe')} if q != 'timing'): show(f); show(f, '--ignored', '--test-threads', '1', '--skip', 'a_tool', '--skip', 'fills', '--skip', 'timing', '--skip', 'time')
