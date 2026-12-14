"""Lane d6-gainmap, round 3: what readers that skip a metadata field show of the gain-map file (design d1), at full
headroom: the base and map as libavif decodes them, the metadata as libavif prints it; the gain applied by the
ISO formula, with the gamma field ignored (read as 1), and with the offsets ignored (read as 0). Against the HDR
rendition: mean light of lit pixels, deltaE ITP medians per band, and the ground.

  python readers.py <design-dir> [...]
"""
import json
import pathlib
import re
import subprocess
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import roundtrip as R  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
AV = S / 'tools' / 'libavif-1.4.2'
M709_TO_2020 = np.array([[0.627404, 0.329283, 0.043313], [0.069097, 0.919540, 0.011363],
                         [0.016391, 0.088013, 0.895596]])


def srgb_decode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def fractions(txt, label):
    line = [l for l in txt.splitlines() if label in l][0]
    return [int(a) / int(b) for a, b in re.findall(r'\(as fraction: (-?\d+)/(\d+)\)', line)]


res = {}
for name in sys.argv[1:]:
    d = S / 'web' / name
    gm = d / 'web-gm.avif'
    txt = subprocess.run([str(AV / 'avifgainmaputil.exe'), 'printmetadata', str(gm)], capture_output=True,
                         text=True).stdout
    # the metadata from the file's own bytes (boxdump.py): libavif 1.4.2's printmetadata prints channel 0's
    # values on all three channels of a three-channel payload (seen on this file), so it is not read here
    import boxdump
    line = [l for l in boxdump.dump(str(gm)).splitlines() if l.startswith('tmap payload:')][0]
    meta = __import__('ast').literal_eval(line.split(':', 1)[1].strip())
    ch = meta['channels']
    mn, mx, gamma = [c['min'] for c in ch], [c['max'] for c in ch], [c['gamma'] for c in ch]
    bo, ao = [c['base_offset'] for c in ch], [c['alternate_offset'] for c in ch]
    out_txt = txt
    subprocess.run([str(AV / 'avifgainmaputil.exe'), 'extractgainmap', str(gm), str(d / 'rd-map.png')],
                   capture_output=True)
    subprocess.run([str(AV / 'avifdec.exe'), '-d', '16', str(gm), str(d / 'rd-base.png')], capture_output=True,
                   check=True)
    mp = imagecodecs.png_decode((d / 'rd-map.png').read_bytes())[..., :3]
    v = mp.astype(np.float64) / (65535.0 if mp.dtype == np.uint16 else 255.0)
    base = imagecodecs.png_decode((d / 'rd-base.png').read_bytes())[..., :3].astype(np.float64) / 65535
    s = srgb_decode(base) @ M709_TO_2020.T
    info = json.loads((d / 'report.json').read_text())
    w, h = info['renditions']['width'], info['renditions']['height']
    ref = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    lit = (ref @ R.Y2020) > 1.0
    out = {'metadata': {'min': mn, 'max': mx, 'gamma': gamma, 'base_offset': bo, 'alternate_offset': ao}}
    for lab, gm_, ko in (('as specified', gamma, True), ('gamma ignored', [1, 1, 1], True),
                         ('offsets ignored', gamma, False)):
        g = np.stack([mn[c] + (mx[c] - mn[c]) * v[..., c] ** (1 / gm_[c]) for c in range(3)], -1)
        kb = np.array(bo) if ko else 0.0
        ka = np.array(ao) if ko else 0.0
        got = np.maximum((s + kb) * np.exp2(g) - ka, 0) * 203.0
        m = R.hdr_measure(got, ref)
        out[lab] = {'light_of_lit_pixels': float((got @ R.Y2020)[lit].mean() / (ref @ R.Y2020)[lit].mean()),
                    **{b: round(x['dE_ITP_p50_p99'][0], 2) for b, x in m.items()}, 'ground': R.ground(got, ref)}
    res[name] = out
    print(name, json.dumps({k: v for k, v in out.items() if k != 'metadata'}), flush=True)
(S / 'results' / 'readers.json').write_text(json.dumps(res, indent=1))
