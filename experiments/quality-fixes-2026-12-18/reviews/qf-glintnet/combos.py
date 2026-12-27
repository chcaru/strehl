import sys; sys.argv[0]='x'
from arms import *
import held
W='STREHL_SITE_LIFT_DETAIL'
w=Window(S/K['b'],program=os.environ['MINE'],store=R/'store',turn=1).wide; base=dict(w.recipe); off=np.load(R/'folds/b-off-card-mine.npy')
rel={'STREHL_PYRAMID_COARSE_EVIDENCE':'relative-contrast'}
C=[('lift off',{W:'whole','STREHL_SITE_LIFT':'off'},'card'),('a wrong word',{W:'on'},'card'),('empty',{W:''},'card'),('sizes said aloud',{W:'sizes'},'card'),
 ('pits',{W:'whole','STREHL_PYRAMID_PITS':'two-reads'}|rel,'card'),
 ('one exposure off',{'STREHL_PYRAMID_ONE_EXPOSURE':'untied'},'card'),('one exposure whole',{W:'whole','STREHL_PYRAMID_ONE_EXPOSURE':'untied'},'card'),('one exposure whole, processor',{W:'whole','STREHL_PYRAMID_ONE_EXPOSURE':'untied'},'processor'),
 ('haze whole',{W:'whole'}|rel,'card'),('haze whole, processor',{W:'whole'}|rel,'processor'),('haze off',rel,'card'),
 ('per-level clamp whole',{W:'whole','STREHL_HULL':'per-level'},'processor'),('per-level clamp',{'STREHL_HULL':'per-level'},'processor'),
 ('gate off whole',{W:'whole','STREHL_PYRAMID_ENSEMBLE':'off'},'card')]
want=sys.argv[1:]; r=held.ranges('b')
for i,(n,x,on) in enumerate(C):
    if want and str(i) not in want: continue
    try:
        with render.held('review glintnet combo',need=14): m=fold(w,base|x,on=on,filled_by=w.build,**({'camera':'ILCE-7CR:100'} if 'ONE_EXPOSURE' in str(x) or 'PITS' in str(x) else {}))
        a=np.ascontiguousarray(m.light); e=held.mesh(a,r); print(i,n,on,'| hash',hashlib.sha256(a.tobytes()).hexdigest()[:16],'| mesh >1 %%: %d quads'%(e[16:-16,16:-16]>1).sum(),'| warnings',m.warnings,flush=True)
    except BaseException as ex: print(i,n,on,'| REFUSED',type(ex).__name__,str(ex)[-420:].replace('\n',' / '),flush=True)
