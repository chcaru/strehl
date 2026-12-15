"""Lane site-sdr: the site's SDR sizes as built today (old script: the tone map of the HDR export)
against the new ones (new script: resized from Strehl's SDR export of the same edits).

For each photograph and size (thumb 640, medium 1600, large 3200):
- the ground control first: over the ground of Strehl's own SDR export (exactly black there, eroded),
  the per cent of the size's pixels exactly black and the largest code;
- the mean light and the median chroma as ratios to Strehl's full-size SDR export (picstats);
- the file's bytes;
- a native crop, old on the left and new on the right, 6 grey pixels apart, at most 400 px a side,
  at the size's own scale, no resampling, the decoded sRGB codes as they are (one display transform).

Before any of it, each measure is shown a failing input (`controls`).

  python measure_tiers.py <rois.json>
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import picstats as ps  # noqa: E402

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
OUT = pathlib.Path(__file__).resolve().parents[1] / 'pictures'
RES = pathlib.Path(__file__).resolve().parents[1] / 'results'
SIZES = ('thumb', 'medium', 'large')


def tier_path(arm, album, pid, size):
    manifest = json.loads((S / arm / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
    photo = next(p for a in manifest['albums'] if a['id'] == album for p in a['photos'] if p['id'] == pid)
    info = photo['sizes'][size]
    staging = {'repo-old-p': 'staging-old-p', 'repo-new-p': 'staging-new-p'}[arm]
    return S / staging / album / pid / f'{size}.{info["hash"]}.avif', info


def controls(ref, tier, mask):
    """Each measure against an input made to fail it."""
    out = {}
    base = ps.stats(tier)
    lifted = np.clip(tier + 3 / 255.0, 0, 1)
    out['ground_on_tier'] = ps.ground(tier, mask)
    out['ground_on_tier_lifted_3_codes'] = ps.ground(lifted, mask)
    dark = ps.srgb_encode(ps.srgb_decode(tier) * 0.8)
    out['light_ratio_gain_0.8'] = ps.stats(dark)['light'] / base['light']
    lab_scale = ps.srgb_decode(tier)
    grey = (lab_scale @ ps.W709)[..., None]
    desat = ps.srgb_encode(grey + 0.8 * (lab_scale - grey))
    out['chroma_ratio_desaturated_0.8'] = ps.stats(desat)['chroma'] / base['chroma']
    return out


def crop(img, x, y, s):
    return (np.round(img[y:y + s, x:x + s] * 255)).astype(np.uint8)


def main():
    rois = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    OUT.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    rows = []
    for tag, roi in rois.items():
        ref, top = ps.read_exact(S / 'dev' / tag / 'sdr.avif')
        ref8 = ps.read_8bit(S / 'dev' / tag / 'sdr.avif')
        refstats = ps.stats(ref)
        row = {'tag': tag, 'sdr_export': refstats, 'sdr_export_top_code': top,
               'pillow_vs_libavif_max_code_diff': int(np.abs(np.round(ref * 255) - np.round(ref8 * 255)).max()),
               'sizes': {}}
        fx, fy = roi['crop']
        for size in SIZES:
            entry = {}
            for arm, label in (('repo-old-p', 'old'), ('repo-new-p', 'new')):
                path, info = tier_path(arm, 'pairs', tag, size)
                img = ps.read_8bit(path)
                mask = ps.ground_mask(ref, img.shape[:2])
                st = ps.stats(img)
                entry[label] = dict(st, **ps.ground(img, mask), bytes=info['bytes'], w=info['w'], h=info['h'],
                                    light_ratio=st['light'] / refstats['light'],
                                    chroma_ratio=st['chroma'] / refstats['chroma'])
                if label == 'old':
                    old = img
                else:
                    new = img
                if tag == next(iter(rois)) and size == 'medium' and label == 'new':
                    row['controls_on_new_medium'] = controls(ref, img, mask)
            s = min(400, old.shape[0], old.shape[1])
            x = int(round(fx * old.shape[1] - s / 2))
            y = int(round(fy * old.shape[0] - s / 2))
            x, y = max(0, min(x, old.shape[1] - s)), max(0, min(y, old.shape[0] - s))
            canvas = np.full((s, 2 * s + 6, 3), 90, np.uint8)
            canvas[:, :s] = crop(old, x, y, s)
            canvas[:, s + 6:] = crop(new, x, y, s)
            name = f'{tag}-{size}-x{x}-y{y}-s{s}-today-vs-strehl-sdr.png'
            Image.fromarray(canvas).save(OUT / name)
            entry['crop'] = name
            row['sizes'][size] = entry
            print(tag, size, 'old light', round(entry['old']['light_ratio'], 3), 'chroma',
                  round(entry['old']['chroma_ratio'], 3), '| new light', round(entry['new']['light_ratio'], 3),
                  'chroma', round(entry['new']['chroma_ratio'], 3), '| ground black % old',
                  round(entry['old']['ground_black_pct'], 2), 'new', round(entry['new']['ground_black_pct'], 2),
                  '| bytes', entry['old']['bytes'], entry['new']['bytes'], flush=True)
        rows.append(row)
    (RES / 'tiers.json').write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
