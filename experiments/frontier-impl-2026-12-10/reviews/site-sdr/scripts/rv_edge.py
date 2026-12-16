"""Review of lane site-sdr: do the site's SDR sizes show in a browser as their decoded codes say?

Headless Microsoft Edge, local files, a fresh profile in scratch, network closed (proxy to a dead port),
device scale 1 (the method of reviews/screen-rest and d6-gainmap). For each file: one page with the AVIF at
its natural size at (0,0); the screenshot's pixels against libavif's decode of the same file. A PNG of the
decode is shot the same way as a control (what Edge does to untagged sRGB codes). Every Edge process started
here is stopped by its id or by its profile path.

  python rv_edge.py OUT FILE...
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np
from PIL import Image

EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
ROOT = pathlib.Path(r'C:\strehl-scratch\impl\review-site')
PROFILE = ROOT / 'edge-profile'


def shoot(page, png, w, h):
    args = [EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-component-update',
            '--disable-extensions', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
            '--force-device-scale-factor=1', '--hide-scrollbars', '--allow-file-access-from-files',
            '--virtual-time-budget=15000', f'--window-size={w},{h}', f'--screenshot={png}', page.resolve().as_uri()]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        proc.communicate(timeout=120)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
        rc = -1
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine "
                        "-like '*review-site\\edge-profile*' } | ForEach-Object { $_.ProcessId }"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
    return rc, r.stdout.split()


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, f in enumerate(sys.argv[2:]):
        f = pathlib.Path(f)
        dec = imagecodecs.avif_decode(f.read_bytes())[..., :3]
        h, w = dec.shape[:2]
        ctrl = out / f'ctrl-{i}.png'
        Image.fromarray(dec, 'RGB').save(ctrl)
        res = {'file': str(f), 'w': w, 'h': h}
        for label, src in (('avif', f), ('png_control', ctrl)):
            page = out / f'page-{i}-{label}.html'
            page.write_text(f'<!doctype html><html><body style="margin:0;background:#808080">'
                            f'<img src="{src.resolve().as_uri()}" style="display:block"></body></html>',
                            encoding='utf-8')
            png = out / f'shot-{i}-{label}.png'
            rc, left = shoot(page, png, w, h)
            got = np.asarray(Image.open(png).convert('RGB'))[:h, :w].astype(np.int16)
            d = np.abs(got - dec.astype(np.int16))
            res[label] = {'edge_exit': rc, 'leftover': left, 'mean_abs': float(d.mean()), 'max_abs': int(d.max()),
                          'pct_equal': float(100 * (d.max(axis=2) == 0).mean()),
                          'shot_black_pct_of_decoded_black': float(
                              100 * ((got.max(axis=2) == 0) & (dec.max(axis=2) == 0)).sum()
                              / max(1, (dec.max(axis=2) == 0).sum()))}
        rows.append(res)
        print(json.dumps(res), flush=True)
    (out / 'edge.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
