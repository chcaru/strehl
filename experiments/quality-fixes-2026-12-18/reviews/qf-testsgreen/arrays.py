import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import subprocess,hashlib,re,json,os,glob
import numpy as np
W='C:/strehl-scratch/impl/wt/qf-testsgreen/'
g=lambda *a: subprocess.run(['git',*a],cwd=W,capture_output=True).stdout
new=[f for f in g('diff','--diff-filter=A','--name-only','e9fb5bd77...bcb71968d').decode().splitlines() if f.endswith(('.npy','.cfa'))]
old=g('ls-tree','-r','--name-only','e9fb5bd77','experiments/m194e-joint-pupil').decode().splitlines()
txt={f:g('show','e9fb5bd77:'+f).decode('utf-8','replace') for f in old if f.endswith(('.json','.jsonl','.md','.csv','.txt','.log','.py','.rs'))}
print(len(new),'new;',len(txt),'tracked text files')
tot=0; miss=[]
for f in new:
    b=g('show','bcb71968d:'+f); tot+=len(b); h=hashlib.sha256(b).hexdigest()
    hits=[k for k,t in txt.items() if h in t]
    # is the hash on a line/region with the file's own name?
    named=[k for k in hits if any(os.path.basename(f) in txt[k][max(0,m.start()-400):m.end()+400] for m in re.finditer(h,txt[k]))]
    s=''
    if f.endswith('.npy'):
        a=np.load(W+f,allow_pickle=False); s=f'{a.dtype} {a.shape} min {a.min()} max {a.max()}'
    else: s='bytes '+repr(b[:12])
    ascii_=re.findall(rb'[\x20-\x7e]{14,}',b[128:])
    print(f.replace('experiments/m194e-joint-pupil/',''),len(b),s[:80],'hash in',len(hits),'named',len(named), 'TEXT' if ascii_ else '')
    if not hits: miss.append(f)
print('total',tot,'missing',len(miss),miss)
used=[k for k in txt]
