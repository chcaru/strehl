import numpy as np, tifffile, cv2, json
a = np.load('G:/strehl-work/tb3-eye-and-hand/bare1/master.npy', mmap_mode='r')
R = 'C:/strehl-scratch/impl/restack/'
P = {'bare1': a, 'green-gold': tifffile.memmap(R + 'green-gold-scarab/master.tiff', mode='r'), 'green': tifffile.memmap(R + 'green-scarab/master.tiff', mode='r')}
print('bare1 equals green-scarab master:', all(np.array_equal(P['bare1'][y:y + 512], P['green'][y:y + 512], equal_nan=True) for y in range(0, 6336, 512)))
ims = []
for k, m in P.items():
    s = np.array(m[::8, ::8]); s = cv2.GaussianBlur(s, (0, 0), .6) * 6
    s = np.clip(s / (1 + s.max(-1, keepdims=True).clip(0)), 0, 1) ** (1 / 2.2)
    im = (s[..., ::-1] * 255).astype(np.uint8).copy(); cv2.putText(im, k, (10, 40), 0, 1.2, (255, 255, 255), 2); ims.append(im)
cv2.imwrite('G:/strehl-work/agent-develop-scarab/look/which.jpg', np.vstack(ims))
