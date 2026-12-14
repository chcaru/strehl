"""Review of lane screen-rest, D6: the owner's HDR Web file and the SDR export of the same edits, as headless
Microsoft Edge draws them, from local files, with a fresh profile in scratch and no network.

Each page shows 400 x 400 px windows at 1:1 (device scale 1) onto the full-size files, side by side; the
screenshot is the browser's composited output (8-bit sRGB PNG). Also an overview page with both files scaled to
600 px wide by the browser (orientation and overall light only).

  python shoot.py            all pages; writes shots/<name>[-<profile>].png and shots/runs.txt
Every Edge process started here is stopped by its process id (the browser's, then any left with this profile).
"""
import pathlib
import subprocess
import time

S = pathlib.Path('C:/strehl-scratch/impl/review-screen2')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PROFILE = S / 'edge-profile'
OUT = S / 'shots'
OUT.mkdir(exist_ok=True)
PAGES = S / 'pages'
PAGES.mkdir(exist_ok=True)
F = S / 'files'
OWNER_WEB = pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1794242079224-12992-0\green-gold-scarab-result-Web.avif')

CROPS = [('harl', 6800, 3000), ('harl', 5200, 2300), ('moth', 747, 2800), ('moth', 1600, 1400),
         ('scarab', 6400, 3000), ('scarab', 4700, 2500)]


def uri(p):
    return pathlib.Path(p).resolve().as_uri()


def window(src, x, y, s=400):
    return (f'<div style="width:{s}px;height:{s}px;overflow:hidden;display:inline-block;margin-right:6px">'
            f'<img src="{uri(src)}" style="display:block;margin-left:-{x}px;margin-top:-{y}px"></div>')


def page(name, body, w, h):
    p = PAGES / f'{name}.html'
    p.write_text('<!doctype html><html><body style="margin:0;background:#5a5a5a;white-space:nowrap">'
                 + body + '</body></html>', encoding='utf-8')
    return p, w, h


def shoot(p, w, h, tag, extra=()):
    png = OUT / f'{p.stem}{tag}.png'
    args = [EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-component-update',
            '--disable-extensions', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
            '--force-device-scale-factor=1', '--hide-scrollbars', '--allow-file-access-from-files',
            '--virtual-time-budget=15000', f'--window-size={w},{h}', f'--screenshot={png}', *extra, uri(p)]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out, _ = proc.communicate(timeout=120)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
        out, rc = b'timeout', -1
    # any process still using this profile was started by this script
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*review-screen2*' } | ForEach-Object { $_.ProcessId }"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
    with open(OUT / 'runs.txt', 'a', encoding='utf-8') as f:
        f.write(f'{png.name} pid {proc.pid} exit {rc} exists {png.exists()} extra {list(extra)} leftover {r.stdout.split()}\n')
    return png


if __name__ == '__main__':
    jobs = []
    for t, x, y in CROPS:
        body = window(F / t / 'sdr.avif', x, y) + window(F / t / 'hdr.avif', x, y)
        jobs.append(page(f'{t}-x{x}-y{y}-s400-sdr-vs-hdrweb', body, 806, 400))
    for t in ('harl', 'moth', 'scarab'):
        body = ''.join(f'<img src="{uri(F / t / k)}" style="width:600px;margin-right:6px">' for k in ('sdr.avif', 'hdr.avif'))
        jobs.append(page(f'{t}-overview-600-sdr-vs-hdrweb', body, 1206, 400))
    body = window(OWNER_WEB, 1073, 649) + window(OWNER_WEB, 400, 600)
    jobs.append(page('owner-web-file-x1073-y649-and-x400-y600-s400', body, 806, 400))
    jobs.append(page('owner-web-file-overview-1206', f'<img src="{uri(OWNER_WEB)}" style="width:1206px">', 1206, 804))
    for p, w, h in jobs:
        print(shoot(p, w, h, ''), flush=True)
    # does the display matter? the same pages with the colour profile forced
    for p, w, h in jobs[:1] + jobs[6:7]:
        print(shoot(p, w, h, '-forced-srgb', ['--force-color-profile=srgb']), flush=True)
        print(shoot(p, w, h, '-forced-hdr10', ['--force-color-profile=hdr10']), flush=True)
