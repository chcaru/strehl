"""Every arm of the guard finished by my own build, straight through `strehl window --finish`, against the author's arrays."""
import sys; from w import *
GUARD = {'STREHL_GLINT_LAYER_SPARE': 'vouched'}
ARMS = {'today': {}, 'today+guard': GUARD, 'ring-8': RING, 'ring-8+guard': RING | GUARD, 'layer-off': LAYEROFF}
REC = lambda n: R/f'qf-glintlines/work/{n}-finish.json'
def rec(n):
    """The author's record of the numbers, checked against the one of my review of this afternoon where there is one."""
    return REC(n)
if __name__ == '__main__':
    for n in sys.argv[1:]:
        o = G/'cols'/n; o.mkdir(parents=True, exist_ok=True)
        for a, s in (ARMS | ({'pits-ring-8': CURE | RING, 'pits-ring-8+guard': CURE | RING | GUARD} if n == 'scarab' else {})).items():
            if not (o/f'{a}.npy').is_file():
                p, m, t = finish(WIN[n], 'arm', s, REC(n)); np.save(o/f'{a}.npy', up(p))
                log = (G/'out/arm/log.txt').read_text(encoding='utf8'); print('   ', *[l for l in log.splitlines() if 'vouches' in l], sep='\n    ')
            b = np.load(R/f'qf-glintlines/fin/{n}/{a}.npy', mmap_mode='r'); p = np.load(o/f'{a}.npy', mmap_mode='r'); print(n, a, p.shape, b.shape, 'values that differ from the author\'s', int((np.asarray(p) != np.asarray(b)).sum()) if p.shape == b.shape else None, flush=True)
