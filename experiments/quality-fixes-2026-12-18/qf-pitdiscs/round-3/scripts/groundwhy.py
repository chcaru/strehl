"""Why the ground rises: by colour, the sum before the clamp, the darkest plane, the middle plane, and how much of the ground the clamp writes, today and under a form; and which size of detail brings the change."""
import sys, numpy as np, torch, replay as r, cure as c, ring12 as q
T=torch.from_numpy; w=r.window(); g,d=q.ground(); near=g&(d<=64); n=sys.argv[1]; up=lambda a: r.upright(w,a)
lo,hi,raw=(np.load(r.G/f'out/{x}.npy') for x in ('lo','hi','raw-rule')); L0=torch.load(r.G/'out/levels-rule.pt'); F=torch.load(r.G/f'out/levels-{n}.pt'); L=F+L0[len(F):]
if len(sys.argv)>2: L=[x.clone() for x in L]
fr,_=c.finish(L); fr=fr.numpy(); M=np.load(r.G/'out/M4.npy')
def told(word,a): print('  %-34s red %8.2f green %8.2f blue %8.2f'%(word,*up(a)[near].mean(0)))
print(r.W,'ground within 64 px of its edge: %d px'%near.sum()); told('the darkest plane',lo); told("today's sum before the clamp",raw); told("the form's sum before the clamp",fr)
for word,a in (('today, share the clamp writes',raw),('form, share the clamp writes',fr)): told(word,(a<=lo).astype(np.float32))
told('today, share within 3 DN under the lowest',((a:=lo-raw)<3).astype(np.float32)); told('today, how far under: median-like mean',np.maximum(lo-raw,0))
print('  what each size adds to the change of the sum:')
for k in range(8):
    if k>=len(F) and True:
        dl=[torch.zeros_like(x) for x in L0]; dl[k]=L[k]-L0[k]
        if float(dl[k].abs().max())==0: continue
    dl=[torch.zeros_like(x) for x in L0]; dl[k]=L[k]-L0[k]; told('%d px'%(2<<k),r.unlift(r.collapse(dl)).numpy())
