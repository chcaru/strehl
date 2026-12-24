"""python run.py <batch>   lines: <out> <exe> <photo> <recipe> <flags: s side files, k seed the key> <arguments...>; one hold of the lock"""
import os,pathlib,subprocess,sys,time,threading
sys.dont_write_bytecode=True
from lock import held,avail
import psutil
S=pathlib.Path('C:/strehl-scratch/impl/qf-review-keyarea'); G=pathlib.Path('G:/strehl-work/qf-review-keyarea')
EXE={'n2':S/'new2-cli.exe','n':S/'new-cli.exe','c26':'C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe','m':S/'main-cli.exe'}
M={'p4':G/'in/p4/master.tiff','p5':G/'in/p5/master.tiff','p6':G/'in/p6/master.tiff','dfly':'G:/strehl-work/qf-keyarea/in/dfly.tiff','stern':'G:/strehl-work/qf-glintring/out/both-sternB/master.tiff'}
jobs=[x.split() for x in open(sys.argv[1]) if x.strip() and x[0]!='#']
with held(pathlib.Path(sys.argv[1]).stem,20.0):
    for out,exe,ph,rec,fl,*rest in jobs:
        out=G/'out'/out
        if out.exists(): print('have',out.name,flush=True); continue
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('STREHL_','RAYON_'))}; env['LOCALAPPDATA']=str(S/'local')
        cmd=[str(EXE[exe]),'develop',str(M[ph]),'--recipe',str(S/'rec'/(rec+'.strehl-edits.json')),'--side-files' if 's' in fl else '--without-side-files','--out',str(out)]
        if 'k' in fl: cmd.append('--seed-ground-key')
        if rest and rest[0]=='preset': cmd+=['--export-presets','C:/strehl-scratch/impl/qf-keyarea/rec/export-presets.json','--preset',rest[1],*rest[2:]]
        else: cmd+=rest
        t=time.time(); p=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=0x4000); peak=[0]
        def watch(q=psutil.Process(p.pid)):
            while p.poll() is None:
                try: peak[0]=max(peak[0],q.memory_info().private)
                except Exception: return
                time.sleep(.2)
        w=threading.Thread(target=watch,daemon=True); w.start(); o,e=p.communicate()
        with open(S/'log/runs.txt','a') as f: f.write('%s\n%s\n%s\n'%(' '.join(cmd),e,o))
        print(out.name,'exit',p.returncode,'%.0f s'%(time.time()-t),'peak private %.1f GB'%(peak[0]/2**30),'free %.0f GB'%avail(),[l for l in e.splitlines() if 'ground' in l][-1:],'' if p.returncode==0 else e[-400:],flush=True)
