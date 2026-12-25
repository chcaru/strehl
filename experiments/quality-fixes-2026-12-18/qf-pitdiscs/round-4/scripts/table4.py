"""One row an arm from the logs of nb.sh: python table4.py <window> ... -> the table of the record"""
import re, sys
for w in sys.argv[1:]:
    T=open(f'../log/f-{w}.txt').read(); R={}
    for l in T.splitlines():
        m=re.match(r'\s*(?:%s )?\s*(?:v-)?(Q3r4|r4a|N\w\d|old3|today|my-rule)\b(.*)'%w,l)
        if not m: continue
        n={'my-rule':'today'}.get(m[1],m[1]); d=R.setdefault(n,{}); x=m[2]
        for key,p in (('foreign',r'\| foreign ([\d.]+ [\d.]+) %'),('pits',r'(P1 .*?) \|'),('flat',r'mended ([\d.]+)'),('worse',r'now fail (\d+)'),('ground',r'worst ([\d.]+) PASS'),('comb',r'over 3 % of the light in ([\d.]+)'),('weave',r'px, on\s+(\d+) glints'),('rims',r'torn px ([\d.]+)'),('clump',r'confirmed ([\d.]+)'),('line6',r'median ([\d.]+, 1 in 20 [\d.]+)')):
            q=re.search(p,x)
            if q: d[key]=q[1].replace(', 1 in 20','')
        if 'clump' in d and 'foreign' not in d:
            q=re.search(r'foreign ([\d.]+) %',x); d['foreign']=q[1] if q else ''
    ks=[k for k in ('foreign','pits','flat','worse','ground','comb','line6','clump','weave','rims') if any(k in d for d in R.values())]; print(w); print('%-6s'%'arm',*('%-*s'%(26 if k=='pits' else 11,k) for k in ks))
    for n,d in R.items(): print('%-6s'%n,*('%-*s'%(26 if k=='pits' else 11,d.get(k,'-')) for k in ks))
