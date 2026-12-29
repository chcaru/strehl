"""The 53 cards, two by two one above the other, at their own size, into the reviewer's scratch. No key, no deck.json."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, pathlib, re
D = pathlib.Path('G:/strehl-work/qf-mends2/trial-4/deck'); O = pathlib.Path('G:/strehl-work/qf-review-mends2/deckv'); C = sorted(D.glob('card-*.png')); s = {cv2.imread(str(c)).shape for c in C}; print(len(C), s)
for i in range(0, len(C), 2):
    v = [cv2.imread(str(c)) for c in C[i:i + 2]]; w = max(q.shape[1] for q in v); v = [np.pad(q, ((0, 6), (0, w - q.shape[1]), (0, 0))) for q in v]; cv2.imwrite(str(O / f's{i + 1:02d}.png'), np.vstack(v))
t = re.sub(r'<(script|style).*?</\1>', '', (D / 'page.html').read_text('utf-8'), flags=re.S); t = re.sub(r'<[^>]*>', ' ', t); print(re.sub(r'\s+', ' ', t)[:900])
