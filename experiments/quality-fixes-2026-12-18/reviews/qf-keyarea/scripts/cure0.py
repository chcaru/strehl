import an; from an import *; import cure
AR='C:/strehl-scratch/impl/qf-keyarea/rec/new/'; an.R=AR; A0=pathlib.Path('G:/strehl-work/qf-keyarea/out')
import psutil
for t,rec in (('jav','jav'),('dfly','dfly')):
    N=tifffile.imread(A0/('m-%s-none.tif'%t))
    for w in ('keep','sloppy'):
        K=tifffile.imread(A0/('%s-%s-%s.tif'%('m' if w=='keep' else 'n',t,w))); cure.run('author %s %s'%(t,w),N,K,inside(poly('%s-%s'%(rec,w))))
print('peak GB',psutil.Process().memory_info().peak_wset/2**30)
