import subprocess,sys,ctypes,time,os
s=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 0
G='G:/strehl-work/tb3-plate-and-motion/'
L='C:/strehl-scratch/impl/tb3-plate-and-motion/%s.list'%s
if n:
    t=open(L).read().splitlines()[:n]; L=G+'test.list'; open(L,'w').write('\n'.join(t)+'\n'); s='test'
t=time.time()
p=subprocess.Popen([G+'target/release/proxy.exe',L,G+s+'.f16',G+s+'.meta'],env=os.environ|{'RAYON_NUM_THREADS':'6'},creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
rc=p.wait()
class C(ctypes.Structure): _fields_=[('cb',ctypes.c_ulong),('pf',ctypes.c_ulong)]+[(x,ctypes.c_size_t) for x in 'abcdefgh']
c=C(); c.cb=ctypes.sizeof(C); ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)),ctypes.byref(c),c.cb)
print('exit',rc,'s %.0f'%(time.time()-t),'peak working set GB %.2f'%(c.a/2**30))
