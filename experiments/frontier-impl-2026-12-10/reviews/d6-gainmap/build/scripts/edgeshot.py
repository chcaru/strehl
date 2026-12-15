"""Review of the d6-gainmap build: headless Edge 159 screenshot of a local page, a fresh profile in scratch, the
network closed, device scale 1. Every Edge process started here is stopped by its process id.

  python edgeshot.py <page.html> <width> <height> <out.png> [extra flags ...]
"""
import pathlib
import subprocess
import sys

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PROFILE = S / 'edge-profile'


def shoot(page, w, h, png, extra=()):
    args = [EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-component-update', '--disable-extensions',
            '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>', '--force-device-scale-factor=1',
            '--hide-scrollbars', '--allow-file-access-from-files', '--virtual-time-budget=20000',
            f'--window-size={w},{h}', f'--screenshot={png}', *extra, pathlib.Path(page).resolve().as_uri()]
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        p.communicate(timeout=180)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
        rc = -1
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*review-d6b*' } | ForEach-Object { $_.ProcessId }"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
    line = f'{pathlib.Path(png).name} pid {p.pid} exit {rc} exists {pathlib.Path(png).exists()} extra {list(extra)} leftover {r.stdout.split()}'
    with open(S / 'edge-runs.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


if __name__ == '__main__':
    shoot(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5:])
