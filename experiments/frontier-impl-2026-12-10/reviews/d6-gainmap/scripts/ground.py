"""Review of lane d6-gainmap: the black ground on the HDR side of the gain-map file. Pixels where the HDR rendition
is exactly 0 in every channel; what libavif's full-headroom decode gives there, against today's HDR file."""
import imagecodecs
import numpy as np

D = 'C:/strehl-scratch/impl/review-d6/dev/'
Y = np.array([0.2627, 0.6780, 0.0593])


def pqd(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


for t in ('scarab', 'moth', 'harl'):
    ref = np.load(D + t + '/web-hdr-nits.npy')
    g = ref.max(-1) == 0
    print(t, 'ground (rendition exactly 0): %.3f of pixels' % g.mean())
    if not g.any():
        continue
    for n in ('gm-q99.avif', 'gm-lossless.avif', 'gm-q99-map60.avif'):
        try:
            a = imagecodecs.png_decode(open(D + t + '/out/dec/' + n + '.hfull.png', 'rb').read())[..., :3]
        except FileNotFoundError:
            continue
        y = pqd(a / 65535.0) @ Y
        print('  %-20s decoded luminance on the ground, nits: p50 %.4f p99 %.4f max %.4f; 10-bit PQ code p50 %.0f'
              % (n, *np.percentile(y[g], [50, 99, 100]), np.percentile(a[g].max(-1) / 64.0, 50)))
    b = imagecodecs.avif_decode(open(D + t + '/out/today-hdr-q99.avif', 'rb').read())
    s = imagecodecs.avif_decode(open(D + t + '/out/gm-q99.avif', 'rb').read())
    print('  today-hdr-q99 ground: largest 10-bit code %d; gain-map base (SDR) ground largest code %d' % (b[g].max(), s[g].max()))
