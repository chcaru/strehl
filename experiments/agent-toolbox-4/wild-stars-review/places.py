"""python places.py : the scarab's lens at places far apart (T5): glints of the whole frame, straight from the RAWs, in four corners and the middle, W1's fit, each place by itself"""
import sys; sys.argv=['x','scarab','.78','.195']; from fitraw import *
y,x=o[:,1],o[:,0]; print('glints',len(o),'y',np.percentile(y,[0,25,50,75,100]).round(),'x',np.percentile(x,[0,25,50,75,100]).round()); my,mx=np.median(y),np.median(x)
for nm,m in (('top left',(y<my)&(x<mx)),('top right',(y<my)&(x>=mx)),('bottom left',(y>=my)&(x<mx)),('bottom right',(y>=my)&(x>=mx))):
    i=np.nonzero(m)[0][:14]
    if len(i)<6: print(nm,'too few',len(i)); continue
    print(nm,'middle of the glints y %d x %d'%(np.median(y[i]),np.median(x[i]))); q,per,chi=run(nm.replace(' ','-'),i)
