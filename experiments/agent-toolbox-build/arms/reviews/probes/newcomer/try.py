import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'scripts')
from bench import *
import traceback, os
W = r'G:\strehl-work\tb3-window\store3\300be2a2eb35247acef07706'
A = {'STREHL_SITE_LIFT_DETAIL': 'whole'}
B = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
C = {'STREHL_HOT_SITES': 'stack'}
D = {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}
w = window(W, at=(1700, 2960), size=800)
print(w)
print('WARN', w.warnings); print('REFUSED', w.refused)
def go(name, s):
    print('=====', name, flush=True)
    try:
        r = arms(w, s, filled_by='a8a67c74b7f2'); print(r); return r
    except BaseException as e:
        print(type(e).__name__, ':', e)
if __name__ == '__main__':
    go('all', {'today': {}, 'A': A, 'B': B, 'C': C, 'D': D})
    for n, s in zip('ABCD', (A, B, C, D)):
        go(n, {'today': {}, n: s})
