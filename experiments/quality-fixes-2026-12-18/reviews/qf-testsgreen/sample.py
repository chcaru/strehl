import subprocess,re,sys
exec(open('G:/strehl-work/tb-review-p2b/waits.py').read().split("print(len(rows))")[0])
W='C:/strehl-scratch/impl/wt/qf-testsgreen/'
idx=[int(a) for a in sys.argv[1:]] or [int((k+.5)*121/20) for k in range(20)]
for i in idx:
    f,ln,_,_=rows[i]; L=open(W+f,encoding='utf-8').read().splitlines()
    s=ln-1
    while s>0 and not re.match(r'\s*(pub(\(.*\))? )?(async )?fn ',L[s]): s-=1
    name=re.search(r'fn (\w+)',L[s])[1]
    test=any('#[test]' in x for x in L[max(0,s-4):s])
    users=sum(len(re.findall(r'\b'+name+r'\(',x)) for x in L)-1
    print(f'=== {i} {f.split("/")[-1]}:{ln} fn {name} {"TEST" if test else f"helper, {users} uses"}')
    a=max(s,ln-12); print('\n'.join(x[:130] for x in L[a:ln+13]))
