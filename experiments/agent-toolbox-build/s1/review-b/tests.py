import sys, subprocess, os, pathlib
from bench import render
R=pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-s1b')
env={k:v for k,v in os.environ.items() if k!='BENCH_LOCKS'}
env['STREHL_TEST_TMP']=os.environ['TEMP']
with render.held('five test files on the made stack'):
  for n in ('test-help','test-bench','test-bench-lost','test-bench-replay','test-bench-measure'):
     p=subprocess.run([sys.executable,'-B',str(R/f'scripts/{n}.py')],capture_output=True,text=True,errors='replace',env=env,cwd=R,timeout=1200)
     (pathlib.Path('G:/strehl-work/tb-review-s1b')/f'{n}.txt').write_text(p.stdout+p.stderr,encoding='utf-8')
     print('=====',n,p.returncode,p.stderr[-160:].replace(chr(10),' | '),flush=True)
  if len(sys.argv)>1:
     for n in ('lost','why'):
        p=subprocess.run([sys.executable,'-B',str(R/'scripts/bench'),'run',n],capture_output=True,text=True,errors='replace',env=env); print('=====',n,p.returncode); print(p.stdout[-3000:]); print(p.stderr[-900:],flush=True)
