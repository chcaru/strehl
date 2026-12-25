"""What the two rules of 'nobody' do, by area: the share of samples at each size where no plane is let in by 1/1000 (today's level stays), and the share where the evidence rule keeps the form out (under half).
WIN NP python count.py <base form> <finished name>"""
import json, sys, numpy as np, torch, replay as r, ring12 as q, blocks as b, fin
f,n=sys.argv[1:3]; w=r.window(); g,d=q.ground(); X0,Y0=w.where(0,0); up=lambda a: r.upright(w,np.broadcast_to(a.astype(np.float32),(12,*a.shape)).copy())[...,1]>.5
dead=torch.load(r.G/f'out/dead-{f}.pt'); size=[x.shape for x in dead]
def full(k): a=dead[k].numpy(); return a.repeat(1<<k,0).repeat(1<<k,1)[:size[0][0],:size[0][1]]
D=[up(full(k)) for k in range(4)]; t=up(fin.ground_share([[2,2,8]]).numpy()<.5); m=up(np.load(r.G/f'out/m-{n}.npy')>.05); raw=up((fin.c.mask(fin.raw,6,12)>.05).numpy())
areas=[('ground within 64 px',g&(d<=64)),('ground beyond',g&(d>64))]
if r.W=='beetle':
    import measure as M
    for p in ('P1','P2'): z=np.load(r.G/f'out/place-{p}.npz'); x=np.zeros(g.shape,bool); x[M.at(M.BOX[p],0)]=z['m']; areas.append((p,x))
P=json.load(open(r.G/'out/things.json')) if (r.G/'out/things.json').exists() else []; x=np.zeros(g.shape,bool)
for p in P: x[p[0],p[1]]=True
areas.append(('thin things',x)); z=np.load(r.G/'out/blocks.npz'); s,a=b.judge(q.A); ok=b.usable(z); bad=ok&~((s>=.5)&(a>=.5))&(z['clamp']>.5); K=lambda c: np.pad(np.kron(c,np.ones((24,24),bool)),((0,g.shape[0]-c.shape[0]*24),(0,g.shape[1]-c.shape[1]*24))); areas+=[('flat blocks',K(bad)),('all judged skin',K(ok))]
print(r.W,'share of px: nobody let in at 2, 4, 8, 16 px, of those where the sum is out of range (the form would act) | kept out by the evidence rule there')
for word,x in areas:
    y=x&raw; print('  %-20s %8d px, out of range %.3f |'%(word,x.sum(),raw[x].mean() if x.any() else 0),' '.join('%.3f'%(k[y].mean() if y.any() else 0) for k in D),'| %.3f'%(t[y].mean() if y.any() else 0))
c=b.cut(t.astype(np.float32))>.5; v=np.load(r.G/f'out/{"v-"+n}.npy'); s2,a2=b.judge(v); print('  flat blocks %d, of which the evidence rule leaves alone %d; thin things it leaves alone %d of %d'%(bad.sum(),(bad&c).sum(),sum(t[p[0],p[1]] for p in P),len(P)))
L=[(X0+int(j)*24+12,Y0+int(i)*24+12) for i,j in np.argwhere(bad&c)]; print('  those blocks, x y:',L[:24])
