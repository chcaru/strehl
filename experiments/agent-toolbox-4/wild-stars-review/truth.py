"""python truth.py : does knowing the lens help detail that is NO glint? The butterfly at f/5.6 (one plane), sharpened with four lenses, held against the same scales taken at f/8, another capture with its own noise.
The lenses are lane W1's, measured on the scarab: nothing here was fitted on the butterfly. Likeness = correlation, band by band, of the two pictures' detail in 128 px tiles, glints masked, f/8 sharpened with the same glass stopped down (phase: only a few degrees).
And how much signal each aperture holds, over the same noise (equal light): the most any sharpening could reach."""
import pickle, numpy as np; from phase import *
Z=pickle.load(open(G+'m/pairs-bf56-bf80.pkl','rb')); L=Z['main']; LENS=dict(measured=lens(-.105,-.006,False),flipped=np.conj(lens(-.105,-.006,False)),round=lens(0,0,False,(0,0),(0,0))); H8=lens(-.105,-.006,True); inv=lambda H,l=.003:np.conj(H)/(abs(H)**2+l); B=[(.05,.1),(.1,.15),(.15,.2),(.2,.25),(.25,.3),(.3,.35),(.35,.4)]
yy=(abs(fy)>1.7*abs(fx))|(0*fx+0*fy>1); print('bands',B,'tiles',len(L))
def like(g5,g8,sec):
    r=[]
    for q in L: r.append([(q[2]*g5*np.conj(g8))[m].real.sum()/np.sqrt((q[3]*abs(g5)**2)[m].sum()*(q[4]*abs(g8)**2)[m].sum()) for m in [sec&(fr>=a)&(fr<b) for a,b in B]])
    return np.array(r)
al=fr>=0
for nm,sec in (('all directions',al),('up-down detail',yy)):
    R={'as taken':like(1.,1.,sec),**{k:like(inv(H),inv(H8),sec) for k,H in LENS.items()}}; print(nm)
    for k,v in R.items(): print(f'   {k:9s}',np.median(v,0).round(3),'| better than the flipped lens in',((v>R["flipped"]).mean(0)*100).round(0) if k=='measured' else '')
one={(q[0],q[1]):q for q in Z['nullB']}; five={(q[0],q[1]):q for q in Z['nullA']}; k=[q for q in L if (q[0],q[1]) in one and (q[0],q[1]) in five]; C=sum(q[2]/q[4][LOW].sum() for q in k); E=sum(one[q[0],q[1]][2]/one[q[0],q[1]][4][LOW].sum() for q in k); F=sum(five[q[0],q[1]][2]/five[q[0],q[1]][4][LOW].sum() for q in k)
hi=(fr>.46)&(fr<.5); band=lambda S:np.array([abs(S[(fr>=a)&(fr<b)].sum()) for a,b in B]); print('tiles in common',len(k),'\nsignal of f/5.6 over f/8, amplitude:',(band(np.abs(C))/band(np.abs(E))).round(2),'(cross spectrum)',np.sqrt(band(F.real)/band(E.real)).round(2),'(each with its own next plane)')
no=[np.median([q[i][hi].mean()/q[i][LOW].mean() for q in k]) for i in (3,4)]; print('noise floor over low-band power f/5.6, f/8',np.array(no).round(6)); print('W1 lens foretells amplitude ratio',[round(float(np.sqrt((abs(LENS["measured"])**2)[(fr>=a)&(fr<b)].mean()/(abs(H8)**2)[(fr>=a)&(fr<b)].mean())),2) for a,b in B],'two perfect lenses',[round(float(np.sqrt((abs(LENS["round"])**2)[(fr>=a)&(fr<b)].mean()/(abs(lens(0,0,True,(0,0),(0,0)))**2)[(fr>=a)&(fr<b)].mean())),2) for a,b in B])
