import subprocess, os, shutil, pathlib, re
G=pathlib.Path('G:/strehl-work/tb-review-window-finish'); H=G/'empty-store'; shutil.rmtree(H,ignore_errors=True); H.mkdir()
e={k:v for k,v in os.environ.items() if not k.upper().startswith(('STREHL_','BENCH_'))}|dict(BENCH_PROGRAM=str(G/'bin/strehl.exe'),BENCH_STORE=str(H),LOCALAPPDATA=str(G/'local'),TEMP=str(G/'temp'),TMP=str(G/'temp'),PYTHONDONTWRITEBYTECODE='1')
for t in ('test-help','test-bench-replay','test-bench-p1'):
    r=subprocess.run(['python','-B',f'scripts/{t}.py'],cwd='C:/strehl-scratch/impl/wt/tb-review-window-finish',env=e,capture_output=True,text=True,errors='replace'); s=r.stdout+r.stderr
    (G/'log'/f'{t}-full.txt').write_text(s,encoding='utf8'); print(t,'exit',r.returncode,re.findall(r'Ran \d+ tests.*|^OK.*|^FAILED.*|^(?:FAIL|ERROR): .*',s,re.M),flush=True)
