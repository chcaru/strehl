"""Question 3: what the turn costs. White noise of 1 % about a flat level, turned by the product: the output's spectrum
against the untouched one is the turn's own loss. Flat control first. Then Lanczos 3 on the same geometry, for comparison.
Phases: run | look"""
import math

import numpy as np
import tifffile

from q2 import plate_of, side
from rv import *  # noqa: F403

D = W / 'q3'
D.mkdir(exist_ok=True)
N, F = 2400, 1500
LEVEL = 0.12
DESC = ('Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; 1.0 is sensor-normalized reference white.\n'
        'DisplayBaseline: {"black":0.0,"white":0.42943272,"contrast":0.55,"exposure_gain":1.0,"shoulder":0.8}')
ANGLES = [0, 0.2, 1, 5, 20, 45, 90]


def master(name, img):
    p = D / (name + '.tiff')
    tifffile.imwrite(p, np.repeat(img[..., None], 3, 2).astype(np.float32), photometric='rgb', description=DESC, metadata=None, rowsperstrip=16, software='Strehl scene-linear master v1')
    return p


def bands(img, ref=None):
    """Radial power spectrum, cycles per pixel, in ten bands to 0.5."""
    a = img.astype(np.float64)
    a -= a.mean()
    w = np.hanning(a.shape[0])[:, None] * np.hanning(a.shape[1])[None]
    p = np.abs(np.fft.fft2(a * w)) ** 2
    fy, fx = (np.fft.fftfreq(n) for n in a.shape)
    r = np.hypot(fy[:, None], fx[None])
    return np.array([p[(r >= lo) & (r < lo + 0.05)].mean() for lo in np.arange(0, 0.5, 0.05)])


def cr(t):
    t = abs(t)
    return np.where(t < 1, 1.5 * t ** 3 - 2.5 * t ** 2 + 1, np.where(t < 2, -0.5 * t ** 3 + 2.5 * t ** 2 - 4 * t + 2, 0))


def l3(t):
    return np.where(abs(t) < 3, np.sinc(t) * np.sinc(t / 3), 0)


def turn(img, deg, kernel, taps):
    """Same geometry as the product: picture turned clockwise by deg."""
    c, s = math.cos(math.radians(-deg)), math.sin(math.radians(-deg))
    yy, xx = np.mgrid[0:F, 0:F] + 0.5 - F / 2
    x, y = N / 2 + c * xx - s * yy - 0.5, N / 2 + s * xx + c * yy - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    out, tot = np.zeros((F, F)), np.zeros((F, F))
    for j in range(1 - taps // 2, taps // 2 + 1):
        wy = kernel(y - y0 - j)
        for i in range(1 - taps // 2, taps // 2 + 1):
            w = wy * kernel(x - x0 - i)
            out += w * img[y0 + j, x0 + i]
            tot += w
    return out / tot


def main():
    rng = np.random.default_rng(5)
    noise = LEVEL * (1 + 0.01 * rng.standard_normal((N, N)))
    flat = np.full((N, N), LEVEL)
    neutral = {'version': 1, 'global': {}, 'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 100, 'speed': 6}}
    ms = {'flat': master('flat', flat), 'noise': master('noise', noise)}
    pics = {}
    with held('q3 kernel', 8):
        for kind, m in ms.items():
            for a in ANGLES:
                d = side('../q3/%s-%g' % (kind, a), neutral, plate_of((N, N), (N / 2, N / 2), (F, F), a))
                pics[kind, a] = tifffile.imread(develop(NCLI, [m, '--recipe', d / 'result.strehl-edits.json', '--side-files', '--color-space', 'srgb'], d / 'o.tif'), key=0)[..., 1].astype(np.float64)
    res = {'flat control: spread of codes': {str(a): [int(pics['flat', a].min()), int(pics['flat', a].max())] for a in ANGLES}}
    base = bands(pics['noise', 0])
    res['quarter turn is the same samples'] = bool(np.array_equal(pics['noise', 90], np.rot90(pics['noise', 0], -1)))
    res['bands, cycles per pixel'] = [round(v, 2) for v in np.arange(0.025, 0.5, 0.05)]
    lin = noise[450:1950, 450:1950]
    lb = bands(lin)
    for a in ANGLES[1:-1]:
        ours, l = turn(noise, a, cr, 4), turn(noise, a, l3, 6)
        got = pics['noise', a]
        res['%g degrees' % a] = {
            'contrast kept, product': [round(float(v), 3) for v in np.sqrt(bands(got) / base)],
            'contrast kept, my Catmull-Rom': [round(float(v), 3) for v in np.sqrt(bands(ours) / lb)],
            'contrast kept, Lanczos 3': [round(float(v), 3) for v in np.sqrt(bands(l) / lb)],
            'product and my Catmull-Rom agree, correlation': round(float(np.corrcoef(got.ravel(), ours.ravel())[0, 1]), 5),
            'local noise by 50 px tile, least and most of the unturned': [round(float(v), 3) for v in np.percentile(
                got.reshape(30, 50, 30, 50).std((1, 3)) / pics['noise', 0].std(), (1, 99))],
        }
    # An edge: how far each kernel overshoots a hard step.
    step = np.where(np.arange(N)[None, :] < N / 2, 0.02, 0.4) * np.ones((N, 1))
    for n, k, t in (('Catmull-Rom', cr, 4), ('Lanczos 3', l3, 6)):
        o = turn(step, 20, k, t)
        res['step overshoot ' + n] = round(float((o.max() - 0.4) / 0.38), 3)
    keep('what the turn costs', res)


if __name__ == '__main__':
    main()
