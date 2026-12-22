import re,glob,os,sys
fs=sorted(glob.glob('C:/strehl-scratch/impl/qf-closeupp0/work/*/*.log'))+sorted(glob.glob('C:/strehl-scratch/impl/restack/*/render.log'))+['C:/strehl-scratch/impl/restack/green-gold-scarab/ladder/render.log','C:/strehl-scratch/impl/qf-review-step34/runs/s17-s4/render.log','C:/strehl-scratch/impl/qf-review-step34/runs/odd-s3/render.log']+sorted(glob.glob('C:/Users/chris/Pictures/Strehl/*/render.log'))+sorted(glob.glob('C:/strehl-scratch/impl/qf-review-closeupp0/work/*/stack.log'))
print('log | planes placed refused | in-focus score | ordinary | chosen | prior alone | share | kept/tiles | rule')
for f in fs:
    s=''.join(x for x in open(f,encoding='utf-8',errors='replace') if len(x)<3000 and ('score' in x or 'prior alone' in x or 'align-result' in x or 'follower' in x))
    m=re.search(r'score ([\d.]+) against ([\d.]+) px; (in-focus|ordinary)[^\n]*?chosen',s) 
    a=re.search(r'score ([\d.]+) against ([\d.]+) px; ([^\n]{0,60})',s)
    p=re.search(r'(\d+) planes? on the prior alone',s); k=re.search(r'(\d+) tiles, (\d+) kept',s)
    r=re.search(r'align-result[^\n]*placed=(\d+) refused=(\d+) total=(\d+)',s)
    if not a and not p: continue
    n=int(r.group(3)) if r else 0
    if not n:
        q=re.search(r'(\d+) of (\d+) planes from the follower',s); n=int(q.group(2)) if q else 0
    pr=int(p.group(1)) if p else -1
    sc=float(a.group(1)) if a else float('nan')
    rule='STOP' if (n and pr/n>.05) or sc>.6 else 'pass'
    name=f.replace('C:/strehl-scratch/impl/','').replace('C:/Users/chris/Pictures/','').replace('\\','/')
    print('%-62s %4d %s | %5.3f | %s | %-28s | %3d | %4.1f %% | %s | %s'%(name,n,('%s/%s'%(r.group(1),r.group(2)) if r else '-'),sc,a.group(2) if a else '-',a.group(3)[:28] if a else '-',pr,100*pr/max(n,1),'%s/%s'%(k.group(2),k.group(1)) if k else '-',rule))
