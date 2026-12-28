import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench, numpy as np, glob, io, contextlib
from bench import window, lies_on, first_look
W='G:/strehl-work/'; N=glob.glob(W+'qf-scarabglints/whole/green-scarab/hand-*/master.tiff')[0]; C=W+'qf-pitcard/whole/scarab-cure3/master.tiff'; T=W+'qf-pitcard/whole/scarab-unset/master.tiff'
FIN=W+'tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json'
WIN={'scarab-1':'scarab','scarab-2':'300be2a2eb35247acef07706','scarab-3':'0d51e8906c6fe35784abf9c0'}
def opened(n):
    with contextlib.redirect_stdout(io.StringIO()): w=window(W+'tb3-window/store3/'+WIN[n],store=W+'tb-masters/store')
    return w
if __name__=='__main__':
    for n in sys.argv[1].split(','):
        w=opened(n); print(n,w.shape,w._place,w._rect,flush=True)
        more={'measured':FIN,'filled_by':w.build}
        if not w.about.get('noise'): more['camera']='ILCE-7CR:100'
        for what,f in (('N',N),('C',C),('T',T)):
            if len(sys.argv)>2 and what not in sys.argv[2]: continue
            print('##',n,what,flush=True)
            try: print(lies_on(f,w,**more),flush=True)
            except Exception as e: print(type(e).__name__,str(e)[:900],flush=True)
