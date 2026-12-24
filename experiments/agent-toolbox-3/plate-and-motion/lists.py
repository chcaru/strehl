import json
R={'gw':'C:/strehl-scratch/impl/qf-c25/runs/u-gw','stern':'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/A','ggs':'C:/strehl-scratch/impl/qf-c25/runs/u-ggs','gs':'C:/strehl-scratch/impl/qf-c25/runs/u-gs','dfly':'C:/strehl-scratch/impl/qf-c25/runs/u-dfly'}
import os
for s,r in R.items():
    g=json.load(open(r+'/result.four-shot-groups.json'));fr=json.load(open(r+'/result.depth.json'))['frames']
    by={os.path.basename(q['member1'].replace('\\','/')):q for q in g['groups']}
    L=[]
    cap=os.path.dirname(g['groups'][0]['member1'].replace('\\','/'))
    fr=[os.path.basename(f) for f in fr]
    for f in fr:
        n=int(f[6:12]); fs=['%s/frame-%06d.ARW.straw'%(cap,n+i) for i in range(4)]
        assert all(os.path.exists(x) for x in fs)
        L.append('|'.join(fs))
    open('C:/strehl-scratch/impl/tb3-plate-and-motion/%s.list'%s,'w').write('\n'.join(L)+'\n')
    print(s,len(L),cap)
