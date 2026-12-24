"""The Cyphogastra's picture after each of its steps, at full size, 16 bit, one frame. Reads the lane's files only."""
import sys, time, os
sys.path.insert(0, 'G:/strehl-work/tb4-compose/code_c')
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
import grade
from grade import *
from looks import look
import hand
A = 'G:/strehl-work/agent-develop-cyphogastra/'; OUT = 'G:/strehl-work/tb4-compose/states/'
FR = hand.FRAME
def framed(a):
    x0, y0, x1, y1 = FR; o = np.zeros((y1 - y0, x1 - x0) + a.shape[2:], a.dtype)
    c = a[y0:y1, x0:min(x1, a.shape[1])]; o[:c.shape[0], :c.shape[1]] = c; return o
def save(name, O):
    np.save(OUT + name + '.npy', framed(O)); print(name, flush=True)
def plain(path):
    M = np.load(path, mmap_mode='r'); O = np.empty((H0, W0, 3), np.uint16)
    def job(y): O[y:y + 264] = (enc(1 - np.exp(-7 * np.maximum(M[y:y + 264].astype(np.float32), 0))) * 65535 + .5).astype(np.uint16)
    with ThreadPoolExecutor(4) as e: list(e.map(job, range(0, H0, 264)))
    return O
def graded(p, matched=True, alpha=True):
    M = np.load(W + 'clean2.npy', mmap_mode='r'); F = wide(p); p['fields'](F)
    if alpha: F['cut'] = np.load(W + 'cut2.npy', mmap_mode='r')
    else: F['alpha'] = np.full((H0, W0), 255, np.uint8)
    if not matched: F['gain'] = F['gain'] - F['matched']; F['matched'] = np.zeros_like(F['matched'])
    else: np.save(OUT + 'map4.npy', F['matched'])
    O = np.empty((H0, W0, 3), np.uint16)
    def job(t):
        y, x = t; h, w = min(528, H0 - y), min(1056, W0 - x); o, _ = window(M, F, p, x, y, w, h)
        O[y:y + h, x:x + w] = (enc(o) * 65535 + .5).astype(np.uint16)
    with ThreadPoolExecutor(4) as e: list(e.map(job, [(y, x) for y in range(0, H0, 528) for x in range(0, W0, 1056)]))
    return O
if __name__ == '__main__':
    save('0-merge', plain(A + 'src/installed/up.npy'))
    save('1-glints', plain(A + 'src/ring-hits/up.npy'))
    save('2-haze', plain(A + 'src/ring-floor-hits/up.npy'))
    save('3-dust', plain(A + 'm/floor/clean2.npy'))
    P = lambda **k: (lambda p: (p.update(k), p)[1])(look(hand.FINISHED))
    save('4-curve', graded(P(hold=0), matched=False, alpha=False))
    save('5-map', graded(P(hold=0), alpha=False))
    save('6-pure', graded(P(), alpha=False))
    save('7-ground', graded(P()))
