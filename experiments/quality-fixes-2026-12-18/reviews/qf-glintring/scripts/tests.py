"""The layer's tests on the good program and on every broken one, device test included; then the ignored device tests of strehl-gpu but for the timings and the room tool."""
import subprocess,re,sys,os,pathlib,time
B='G:/strehl-work/qf-review-glintring/bin/'; out=open('C:/strehl-scratch/impl/qf-review-glintring/tests.txt','a',encoding='utf-8')
def say(s): print(s,flush=True); out.write(s+'\n'); out.flush()
def go(tag,cmd,limit=400):
    t=time.time()
    try: r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=limit)
    except subprocess.TimeoutExpired: say(tag+' TIMED OUT'); return
    bad=re.findall(r'^test (\S+) \.\.\. FAILED',r.stdout,re.M); res=re.findall(r'^test result: .*',r.stdout,re.M)
    say('%s exit %d | %s | failed: %s | %d s'%(tag,r.returncode,' '.join(x.split(';  finished')[0][:110] for x in res),[b.split('::')[-1] for b in bad],time.time()-t))
what=sys.argv[1]
if what=='layer':
    for n in ('good','wider','narrower','light','shifted','host','device','word','default'):
        go('layer tests, '+n,[B+'test-%s.exe'%n,'glint_layer','--include-ignored','--test-threads','1'])
elif what=='lib':
    go('whole strehl-cli unit tests, '+sys.argv[2],[B+'test-%s.exe'%sys.argv[2],'--test-threads','6'],800)
else:
    D=pathlib.Path('G:/strehl-work/qf-review-glintring/target/debug/deps')
    log=open('C:/strehl-scratch/impl/qf-review-glintring/checks/gpu-tests-build.log',encoding='utf-8',errors='replace').read()
    skip={'timing'}
    for n,e in re.findall(r'Executable tests\\(\S+)\.rs \((.*?\.exe)\)',log):
        if True:
            if n in skip: say('strehl-gpu %s not run (timings)'%n); continue
            a=[e,'--ignored','--test-threads','1']
            if n=='room': a+=['--skip','fill']
            if n=='group-check': a+=['--skip','timing','--skip','cost']
            go('strehl-gpu '+n,a,300)
