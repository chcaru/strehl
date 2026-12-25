import numpy as np
O='G:/strehl-work/qf-scarabfaults/arr/'
W=[np.load(O+'win-%d.npy'%l,mmap_mode='r')[384:1184,616:1416].astype(int) for l in range(8)]
ref=np.median(np.stack(W[3:6]),0)
for l in range(3): d=np.abs(W[l]-ref); print('level',l,'more than 10 planes off levels 3-5: %.3f, more than 20: %.3f, more than 40: %.3f'%((d>10).mean(),(d>20).mean(),(d>40).mean()))
