"""The switch that main has already, STREHL_PYRAMID_ONE_EXPOSURE, beside the lane's: how much of the mesh each takes, by my measure and by the hunt's."""
import sys; A=sys.argv[1:]; sys.argv[0]='x'
from arms import *
import held
sys.path.insert(0,r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\verify'); sys.path.insert(0,r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\scripts')
import net
M=np.array(net.mat.MATRIX['scarab'],'f4').T
for n in A:
    w=Window(S/K[n],program=os.environ['MINE'],store=R/'store',turn=1).wide; base=dict(w.recipe); r=held.ranges(n)
    for t,x in (('today',{}),('whole',{'STREHL_SITE_LIFT_DETAIL':'whole'}),('one exposure on',{'STREHL_PYRAMID_ONE_EXPOSURE':'on'}),('one exposure untied',{'STREHL_PYRAMID_ONE_EXPOSURE':'untied'}),('untied + whole',{'STREHL_PYRAMID_ONE_EXPOSURE':'untied','STREHL_SITE_LIFT_DETAIL':'whole'})):
        f=R/'folds'/f'{n}-{t.replace(" ","_")}-one.npy'
        with render.held('review glintnet one',need=14): a=np.ascontiguousarray(fold(w,base|x,on='card',filled_by=w.build,**({'camera':'ILCE-7CR:100'} if n=='b' and 'EXPOSURE' in str(x) else {})).light)
        np.save(f,a); held.say(n+' '+t,held.mesh(a,r)); s,o,l=net.score(net.codes(a/14848@M,2.),2); print('      the hunt\'s measure: %.3f %%'%(100*(int(s.sum())-int(o.sum()))/l.sum()),flush=True)
