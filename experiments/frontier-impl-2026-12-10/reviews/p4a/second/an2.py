import re, sys, numpy as np
rows=[]
for line in open(sys.argv[1]):
    m=re.match(r'(\S+) r(\S+) s(\d): (\d+) windows', line)
    if not m: continue
    case,r=m.group(1),float(m.group(2))
    sh=[[r,-0.8],[1-r,-1-r/2],[1+r/2,-r]]
    for k,mm in enumerate(re.finditer(r'm\d err \(([+-][\d.]+|NaN), ([+-][\d.]+|NaN)\) sigma \(([\d.]+|NaN), ([\d.]+|NaN)\) ([^;]+);', line)):
        for a in range(2):
            t=sh[k][a]; res=t-np.round(t)
            rows.append((case,r,res,float(mm.group(1+a)),float(mm.group(3+a)),mm.group(5)=='accepted'))
acc=[x for x in rows if x[5]]
e=np.array([x[3] for x in acc]); s=np.array([x[4] for x in acc]); res=np.array([x[2] for x in acc])
print('accepted %d of %d: rms %.4f worst %.4f; within 2 sigma %.1f %%; within 3 sigma %.1f %%; slope of error on residual %+.4f; mean |e|/sigma %.2f'%(len(e),len(rows),np.sqrt((e**2).mean()),np.abs(e).max(),100*(np.abs(e)<=2*s).mean(),100*(np.abs(e)<=3*s).mean(),(e*res).sum()/(res*res).sum(),np.mean(np.abs(e)/s)))
for r in sorted(set(x[1] for x in acc)):
    ee=np.array([x[3]*np.sign(x[2]) if x[2]!=0 else 0 for x in acc if x[1]==r])
    print('  r %.1f: signed error toward the residual, mean %+.4f over %d'%(r,ee.mean(),len(ee)))
