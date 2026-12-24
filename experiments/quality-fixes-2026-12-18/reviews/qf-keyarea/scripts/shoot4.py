"""Second look: the zoomed view of both builds after eight seconds at rest, twice each."""
import shoot3; from shoot3 import *
if __name__=='__main__':
    Z3=Z/'z3.json'; Z3.write_text(json.dumps({'schema':1,'settle_ms':8000,'phases':[zoom]}))
    with held('shoot4',12.0):
        for i in (1,2):
            for tag,exe in (('c26',shoot.OLD),('new',NEW2)): shot2(exe,'rest%d-%s'%(i,tag),'dragonfly',ve,None,None,script=Z3)
    im={k:np.asarray(Image.open(S/'shots'/(k+'.png')).convert('RGB'),float)[130:976,54:1200] for k in ('rest1-c26','rest2-c26','rest1-new','rest2-new','zoomed-c26','zoomed-new')}
    for x,y in (('rest1-c26','rest2-c26'),('rest1-new','rest2-new'),('rest1-c26','rest1-new'),('rest1-c26','zoomed-c26'),('rest1-new','zoomed-new')):
        d=np.abs(im[x]-im[y]).max(2); say('REST',x,'against',y,'pixels that differ: %.1f %%, largest %d'%(100*(d>0).mean(),d.max()))
