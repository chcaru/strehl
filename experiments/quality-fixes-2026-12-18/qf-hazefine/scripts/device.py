import subprocess,os
D='G:/strehl-work/qf-hazefine/device/'
bad=0
for exe,args in (('self_test-7a7906b56af58b0b.exe',[]),('fold-2aa440ef215a6066.exe',['relative']),('relative_evidence_fuzz-6f84a86e8dd0fefa.exe',['the_rule'])):
    x=subprocess.run([D+exe,*args,'--include-ignored','--nocapture','--test-threads','1'],cwd='C:/strehl-scratch/impl/wt/qf-hazefine/crates/strehl-gpu',capture_output=True,text=True,errors='replace',env={k:v for k,v in os.environ.items() if not k.startswith('STREHL_')})
    print(exe,x.returncode); print(x.stdout[-3500:]); print(x.stderr[-3500:]); bad|=x.returncode
raise SystemExit(bad)
