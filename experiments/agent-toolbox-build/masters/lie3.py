from lie1 import *
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench
L=sys.modules['bench.lies_on']
for n in WIN:
    x,y,w,h=where(n); c=np.s_[64:-64,64:-64]; F={k:np.array(np.load(GL+f'{k}2-{n}.npy',mmap_mode='r')[c]) for k in('both','on','cure')}; g=lambda p: strip(p,x+64,y+64,w-128,h-128); n_,c_,t_=g(N),g(C),g(T)
    def patch(a,b,s): a=a.copy(); a[400:400+s,400:400+s]=b[400:400+s,400:400+s]; return a
    for s,m,f in(('N/both',n_,'both'),('C/cure',c_,'cure'),('N/on',n_,'on'),('N/cure',n_,'cure'),('today/cure',t_,'cure'),('today/both',t_,'both'),('N 1%/both',n_*1.01,'both'),('N .4% darker',n_*.996,'both'),('N moved',L.moved(n_),'both'),('C moved',L.moved(c_),'cure'),('N 300 cure',patch(n_,c_,300),'both'),('C 300 N',patch(c_,n_,300),'cure'),('N 300 on',patch(n_,F['on'],300),'both')):
        k,v=L.kind(m,F[f]); print(n,f'{s:<14}{k:<26}',{a:float(np.round(b,5)) for a,b in v.items() if a!='worst'},'way',{o:np.round(L.way(m,F[o],F[f]),2) for o in F if o!=f},flush=True)
