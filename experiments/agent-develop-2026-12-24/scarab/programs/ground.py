"""ground.py: what parts the animal from the ground: each channel lifted, and the red one's level on the ground."""
import numpy as np, cv2
D = 'G:/strehl-work/agent-develop-scarab/'
s = np.load(D + 'up3.npy'); print(s.shape)
for n, (y, x) in dict(corner=(200, 200), glow_leg=(2300, 1000), glow_foot=(3050, 1000), red_smudge=(2620, 740), near_head=(450, 780), middle=(2500, 1100)).items():
    p = s[y:y + 30, x:x + 30].reshape(-1, 3); print(n, 'median', np.median(p, 0).round(5), 'sd', p.std(0).round(5))
v = [np.clip(s[..., c] / t, 0, 1) ** .5 for c, t in ((0, .004), (1, .004), (2, .004))]
im = np.hstack([cv2.resize(q, (700, 1050), interpolation=cv2.INTER_AREA) for q in v]); cv2.imwrite(D + 'look/channels.jpg', (im * 255).astype(np.uint8))
