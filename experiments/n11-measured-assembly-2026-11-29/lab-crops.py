"""Lab groups through the N11 probe: native crops side by side and a noise read.

  python lab-crops.py PROBE_OUT OUT_PREFIX [--ground I] [--gain G]

Reads the probe's `crops.json` and `ARM-I.f32` crops (white-balanced linear RGB,
black-subtracted). For every crop writes one PNG with the arms left to right (4 px
gaps, unresampled), each with the same display transform: linear times a scale set
from the first arm's 99.5th percentile of that crop (times --gain), clipped, sRGB
gamma. Prints the transform. For crop --ground (plain dark ground) prints each arm's
high-pass noise: the standard deviation per channel after removing a 9 px box mean.
What fools it: smoothing lowers it as well as averaging does; read it with the
detail crops beside it.
"""
import argparse
import json
import pathlib

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('probe', type=pathlib.Path)
    ap.add_argument('out')
    ap.add_argument('--ground', type=int, default=None)
    ap.add_argument('--gain', type=float, default=1.0)
    a = ap.parse_args()
    meta = json.loads((a.probe / 'crops.json').read_text())
    arms = meta['arms']
    result = {'arms': arms, 'crops': []}
    for i, c in enumerate(meta['crops']):
        x, y, w, h = c['crop']
        imgs = {arm: np.fromfile(a.probe / f'{arm}-{i}.f32', dtype='<f4').reshape(h, w, 3) for arm in arms}
        scale = a.gain / max(float(np.percentile(imgs[arms[0]], 99.5)), 1e-6)
        panel = np.full((h, len(arms) * (w + 4) - 4, 3), 255, np.uint8)
        for j, arm in enumerate(arms):
            panel[:, j * (w + 4):j * (w + 4) + w] = (srgb(imgs[arm] * scale) * 255 + 0.5).astype(np.uint8)
        name = f'{a.out}-crop{i}-x{x}-y{y}-{w}.png'
        Image.fromarray(panel).save(name)
        entry = {'crop': c['crop'], 'png': name, 'display': f'linear x {scale:.3e}, clip, sRGB gamma',
                 'arms_left_to_right': arms}
        if a.ground == i:
            noise = {}
            for arm, im in imgs.items():
                hp = im - np.stack([uniform_filter(im[..., ch], 9) for ch in range(3)], -1)
                noise[arm] = [round(float(hp[8:-8, 8:-8, ch].std()), 3) for ch in range(3)]
            entry['highpass_noise_rgb'] = noise
        print(json.dumps(entry))
        result['crops'].append(entry)
    pathlib.Path(a.out + '.json').write_text(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
