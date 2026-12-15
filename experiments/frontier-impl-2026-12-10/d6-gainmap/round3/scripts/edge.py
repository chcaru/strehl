"""Lane d6-gainmap, Strehl's writer in a real browser: headless Microsoft Edge, local files, a fresh profile in
scratch, network closed, device scale 1 (the method of reviews/screen-rest and reviews/d6-gainmap). Every Edge
process started here is stopped by its id.

1. For each picture, two 400 px native windows (the most pixels above 203 nits; the most colour), four panels:
   the SDR rendition as an 8-bit PNG (control), web-sdr.avif (plain SDR export), web-hdr.avif (today's Web
   file), web-gm.avif (Strehl's gain-map file). Each panel against the SDR rendition.
2. The fixtures, whole: the review's libavif file (HDR base, horizontal bars; SDR alternate, vertical bars),
   Strehl's container with the same roles and a 10-bit map (as the export writes), with an 8-bit map, and
   with a 10-bit map stored with gamma 4 (as a channel with ground is), written by the ignored test
   `write_swapped_fixture`; Strehl's with offsets of 1/64 (as the export's default design writes); and a plain PQ
   file of the base. The alternate's codes are 231 and 63 (green). Vertical bars mean
   the map was read and applied at headroom 0.

  python edge.py [fixtures]
"""
import json
import pathlib
import subprocess

import imagecodecs
import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PROFILE = S / 'edge-profile'
OUT, PAGES = S / 'shots', S / 'pages'
OUT.mkdir(exist_ok=True)
PAGES.mkdir(exist_ok=True)
CS = 400
Y709 = np.array([0.2126, 0.7152, 0.0722])
Y2020 = np.array([0.2627, 0.6780, 0.0593])
FILES = ['sdr-ref.png', 'web-sdr.avif', 'web-hdr.avif', 'web-gm.avif']


def uri(p):
    return pathlib.Path(p).resolve().as_uri()


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def oklab(lin):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return np.cbrt(np.maximum(lin @ m1.T, 0)) @ m2.T


def compare(got8, ref8):
    g, r = got8.astype(np.float64), ref8.astype(np.float64)
    d = np.abs(g - r)
    lg, lr = srgb_decode(g / 255), srgb_decode(r / 255)
    de = np.linalg.norm(oklab(lg) - oklab(lr), axis=-1) * 100
    lit = (lr @ Y709) > 0.002
    return {'light_ratio': float((lg @ Y709).mean() / max((lr @ Y709).mean(), 1e-12)), 'mean_abs': float(d.mean()),
            'max_abs': float(d.max()), 'dE_ok_x100_p99_lit': float(np.percentile(de[lit], 99)) if lit.any() else None}


def shoot(page, w, h):
    png = OUT / f'{page.stem}.png'
    args = [EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-component-update',
            '--disable-extensions', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
            '--force-device-scale-factor=1', '--hide-scrollbars', '--allow-file-access-from-files',
            '--virtual-time-budget=15000', f'--window-size={w},{h}', f'--screenshot={png}', uri(page)]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        proc.communicate(timeout=120)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
        rc = -1
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*d6-gainmap\\edge-profile*' } | ForEach-Object { $_.ProcessId }"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
    with open(OUT / 'runs.txt', 'a', encoding='utf-8') as f:
        f.write(f'{png.name} pid {proc.pid} exit {rc} exists {png.exists()} leftover {r.stdout.split()}\n')
    return png


def pick(sdr8, hdr):
    H, W, _ = sdr8.shape
    y = hdr @ Y2020
    s = sdr8 / 255.0
    best_hi = best_col = None
    for yy in range(0, H - CS, 50):
        for xx in range(0, W - CS, 50):
            t = (slice(yy, yy + CS), slice(xx, xx + CS))
            hi = float((y[t] > 203).mean() + 1e-3 * y[t].max() / 1000)
            col = float((s[t].max(-1) - s[t].min(-1)).mean())
            if best_hi is None or hi > best_hi[0]:
                best_hi = (hi, xx, yy)
            if best_col is None or col > best_col[0]:
                best_col = (col, xx, yy)
    return {'glints': best_hi[1:], 'colour': best_col[1:]}


def main(only_fixtures=False):
    res = []
    picks = {}
    for tag in (() if only_fixtures else ('harl', 'moth', 'scarab')):
        d = S / 'web' / tag
        info = json.loads((d / 'report.json').read_text())
        w, h = info['renditions']['width'], info['renditions']['height']
        sdr = np.fromfile(d / 'sdr.f32', '<f4').reshape(h, w, 3)
        hdr = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3)
        ref8 = np.round(np.clip(sdr, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(ref8).save(d / 'sdr-ref.png')
        picks[tag] = pick(ref8, hdr)
        for region, (x, y) in picks[tag].items():
            body = ''.join(f'<div style="width:{CS}px;height:{CS}px;overflow:hidden;display:inline-block;'
                           f'margin-right:6px"><img src="{uri(d / f)}" style="display:block;margin-left:-{x}px;'
                           f'margin-top:-{y}px"></div>' for f in FILES)
            page = PAGES / f'{tag}-{region}-x{x}-y{y}-s{CS}.html'
            page.write_text('<!doctype html><html><body style="margin:0;background:#5a5a5a;white-space:nowrap">'
                            + body + '</body></html>', encoding='utf-8')
            png = shoot(page, len(FILES) * CS + 6 * (len(FILES) - 1), CS)
            a = np.asarray(Image.open(png).convert('RGB'))
            row = {'shot': png.name, 'tag': tag, 'region': region, 'x': x, 'y': y}
            for i, f in enumerate(FILES):
                row[f] = compare(a[:, i * (CS + 6):i * (CS + 6) + CS], ref8[y:y + CS, x:x + CS])
            res.append(row)
            print(png.name, {f: round(row[f]['light_ratio'], 3) for f in FILES}, flush=True)
    # fixtures
    fx = [S / 'fixtures' / 'review-libavif-hdrbase-horizontal-sdralt-vertical.avif',
          S / 'fixtures' / 'strehl-swapped-map10.avif',
          S / 'fixtures' / 'strehl-swapped-map8.avif',
          S / 'fixtures' / 'strehl-swapped-map10-gamma4.avif',
          S / 'fixtures' / 'strehl-swapped-map10-offset64.avif',
          S / 'fixtures' / 'review-libavif-plain-hdr-horizontal.avif']
    body = ''.join(f'<img src="{uri(f)}" style="display:inline-block;margin-right:6px">' for f in fx)
    page = PAGES / 'fixtures-libavif-swapped-strehl-swapped-plain-pq.html'
    page.write_text('<!doctype html><html><body style="margin:0;background:#5a5a5a;white-space:nowrap">'
                    + body + '</body></html>', encoding='utf-8')
    png = shoot(page, len(fx) * 518 - 6, 256)
    a = np.asarray(Image.open(png).convert('RGB')).astype(np.float64)
    for i, f in enumerate(fx):
        p = a[:256, i * 518:i * 518 + 512, 1]
        row = {'fixture': f.name, 'column_contrast': float(np.abs(np.diff(p.mean(0))).max()),
               'row_contrast': float(np.abs(np.diff(p.mean(1))).max()),
               'green_at_y0x0_y0x40_y40x0_y40x40': [float(p[y, x]) for y, x in ((0, 0), (0, 40), (40, 0), (40, 40))]}
        row['shows'] = 'vertical bars (map applied)' if row['column_contrast'] > row['row_contrast'] else 'horizontal bars (base)'
        res.append(row)
        print(row, flush=True)
    name = 'edge-fixtures.json' if only_fixtures else 'edge-measure.json'
    if not only_fixtures:
        (S / 'results' / 'edge-picks.json').write_text(json.dumps(picks, indent=1))
    (S / 'results' / name).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    import sys
    main(only_fixtures=sys.argv[1:] == ['fixtures'])
