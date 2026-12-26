import subprocess, os, glob, re, collections
G='G:/strehl-work/tb-review-window-finish'; D=G+'/target/release/deps'; C='C:/strehl-scratch/impl/wt/tb-review-window-finish/crates/strehl-cli'
e={k:v for k,v in os.environ.items() if not k.upper().startswith('STREHL_')}|dict(STREHL_CAPTURES=G+'/no-such',STREHL_FOURSHOT_CAPTURES=G+'/no-such',CARGO_MANIFEST_DIR=C,LOCALAPPDATA=G+'/local',TEMP=G+'/temp',TMP=G+'/temp')
def go(t,*a):
    r=subprocess.run([glob.glob(f'{D}/{t}-*.exe')[0],*a],cwd=C,env=e,capture_output=True,text=True,errors='replace'); return r.returncode,r.stdout+r.stderr
for t in ('keep_window','pits_whole'):
    c,s=go(t,'--test-threads','4'); print(t,'exit',c); print('\n'.join(l for l in s.splitlines() if l.startswith('test ')),flush=True)
c,s=go('pits_whole','--ignored','--nocapture','a_finished_window_inside'); print('the ignored one, exit',c,'\n'.join(l for l in s.splitlines() if ':' in l and ('deepest' in l or 'test ' in l))[-1500:],flush=True)
n=collections.Counter()
for i in range(4):
    c,s=go('strehl_cli'); print('lib run',i,'exit',c,re.findall(r'test result.*',s),flush=True); n.update(re.findall(r'^test (\S+) \.\.\. FAILED',s,re.M))
print(*n.items(),sep='\n')
