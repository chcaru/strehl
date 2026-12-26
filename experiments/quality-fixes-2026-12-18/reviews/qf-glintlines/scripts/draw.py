"""draw.py OUT WINDOW x-y[:d] ... : crops of 64 px at 4x from the fresh places: shot, layer off, today, today + guard, ring 8, ring 8 + guard; :d is five times darker"""
import sys; from w import *; import cv2
def tone(v, g): v = np.clip(v*g, 0, 1); return (255*np.where(v <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)).astype(np.uint8)
if __name__ == '__main__':
    out, n = sys.argv[1:3]; Q = np.load(G/f'cols/fresh-{n}.npz'); rows = []
    for a in sys.argv[3:]:
        p = a.split(':')[0]; g = .45/np.percentile(Q[f'{p}|shot'], 85)*(1/5 if a.endswith(':d') else 1); line = []
        for b in ('shot', 'layer-off', 'today', 'today+guard', 'ring-8', 'ring-8+guard'):
            u = np.pad(tone(Q[f'{p}|{b}'], g).repeat(4, 0).repeat(4, 1), ((16, 4), (0, 4), (0, 0))).copy(); cv2.putText(u, f'{p} {b}', (2, 12), 0, .42, (255,)*3, 1, cv2.LINE_AA); line.append(u)
        rows.append(np.hstack(line))
    cv2.imwrite(out, np.vstack(rows)[..., ::-1])
