"""Lane d6-gainmap: what headless Microsoft Edge draws of each candidate file, at native scale, against the SDR
rendition. The method of the screen-rest review (reviews/screen-rest/scripts/d6-shoot.py): local files, a fresh
profile in scratch, network closed, device scale 1; every Edge process started here is stopped by its id.

  python shoot.py            pages, screenshots (default and --force-color-profile=hdr10), measure.json
Panels per page (each 400 x 400, 6 px gaps): the SDR rendition as an 8-bit PNG (control), sdr-q99.avif,
today-hdr-q99.avif (today's Web file stand-in), gm-q99.avif (the candidate), gm-q95.jpg (the JPEG candidate).
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import proto as P  # noqa: E402

S = P.S
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PROFILE = S / 'edge-profile'
OUT, PAGES = S / 'shots', S / 'pages'
OUT.mkdir(exist_ok=True)
PAGES.mkdir(exist_ok=True)
FILES = ['sdr-ref.png', 'sdr-q99.avif', 'today-hdr-q99.avif', 'gm-q99.avif', 'gm-q95.jpg']
CS = 400


def uri(p):
    return pathlib.Path(p).resolve().as_uri()


def pick(tag):
    d = S / 'dev' / tag
    ref = P.read_png(d / 'web-sdr16.png')
    hdr = np.load(d / 'web-hdr-nits.npy')
    H, W, _ = ref.shape
    y = hdr @ P.Y2020
    s8 = ref / 257.0
    best_hi, best_col = None, None
    for yy in range(0, H - CS, 50):
        for xx in range(0, W - CS, 50):
            t = (slice(yy, yy + CS), slice(xx, xx + CS))
            hi = float((y[t] > P.WHITE).mean() + 1e-3 * y[t].max() / 1000)
            col = float((s8[t].max(-1) - s8[t].min(-1)).mean())
            if best_hi is None or hi > best_hi[0]:
                best_hi = (hi, xx, yy)
            if best_col is None or col > best_col[0]:
                best_col = (col, xx, yy)
    return {'highlights': best_hi[1:], 'colour': best_col[1:]}


def shoot(page, w, h, tag, extra=()):
    png = OUT / f'{page.stem}{tag}.png'
    args = [EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-component-update',
            '--disable-extensions', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
            '--force-device-scale-factor=1', '--hide-scrollbars', '--allow-file-access-from-files',
            '--virtual-time-budget=15000', f'--window-size={w},{h}', f'--screenshot={png}', *extra, uri(page)]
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
        f.write(f'{png.name} pid {proc.pid} exit {rc} exists {png.exists()} extra {list(extra)} leftover {r.stdout.split()}\n')
    return png


def main():
    picks, res = {}, []
    for tag in ('harl', 'moth', 'scarab'):
        d = S / 'dev' / tag
        o = d / 'out'
        ref = P.read_png(d / 'web-sdr16.png')
        ref8 = np.clip(np.round(ref / 257.0), 0, 255).astype(np.uint8)
        Image.fromarray(ref8).save(o / 'sdr-ref.png')
        picks[tag] = pick(tag)
        for region, (x, y) in picks[tag].items():
            body = ''.join(f'<div style="width:{CS}px;height:{CS}px;overflow:hidden;display:inline-block;'
                           f'margin-right:6px"><img src="{uri(o / f)}" style="display:block;margin-left:-{x}px;'
                           f'margin-top:-{y}px"></div>' for f in FILES)
            page = PAGES / f'{tag}-{region}-x{x}-y{y}-s{CS}.html'
            page.write_text('<!doctype html><html><body style="margin:0;background:#5a5a5a;white-space:nowrap">'
                            + body + '</body></html>', encoding='utf-8')
            W = len(FILES) * CS + 6 * (len(FILES) - 1)
            for extra, suffix in (((), ''), (('--force-color-profile=hdr10',), '-hdr10')):
                png = shoot(page, W, CS, suffix, extra)
                a = np.asarray(Image.open(png).convert('RGB'))
                refc = ref[y:y + CS, x:x + CS]
                row = {'shot': png.name, 'tag': tag, 'region': region, 'x': x, 'y': y}
                for i, f in enumerate(FILES):
                    panel = a[:, i * (CS + 6):i * (CS + 6) + CS]
                    row[f] = P.sdr_compare(panel, refc)
                res.append(row)
                print(png.name, {f: round(row[f]['light_ratio'], 3) for f in FILES}, flush=True)
    (S / 'results' / 'edge-picks.json').write_text(json.dumps(picks, indent=1))
    (S / 'results' / 'edge-measure.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
