"""take the dust pane out of the flat pile: how much of the dust comes back? (full size, 16 bit)"""
import numpy as np
O = 'G:/strehl-work/tb4-compose/states/'; N = ['0-merge', '1-glints', '2-haze', '3-dust', '4-curve', '5-map', '6-pure', '7-ground']
S = [np.load(O + n + '.npy', mmap_mode='r') for n in N]; H = S[0].shape[0]; covered = moved = 0
for y in range(0, H, 600):
    p = [np.asarray(s[y:y + 600]) for s in S]; k = (p[2] != p[3]).any(-1) & (np.abs(p[3].astype(int) - p[2]).max(-1) > 257); out = p[0].copy()
    for i in (1, 2, 4, 5, 6, 7): c = (p[i - 1] != p[i]).any(-1); out[c] = p[i][c]
    covered += k.sum(); moved += ((np.abs(out.astype(int) - p[7]).max(-1) > 257) & k).sum()
print('covered by over 1 of 255:', covered, ' of these moved with the pane taken out:', moved)
