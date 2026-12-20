"""Session 2B (2026-12-20): a lamp-only power test. No camera, no capture, no host session, no hold.

    python lamplog.py on MINUTES       the lamp's plug on with its own off timer armed in the same request
    python lamplog.py log MAX_MIN      (detached) every 2 s: the lamp plug's Shelly.GetStatus (voltage, current,
                                       power, temperature, signal; answered or not, latency), the PC's CPU load,
                                       the GPU's load and power; the camera plug once a minute (read only). At its
                                       end (MAX_MIN, or STOP-LOG) it turns the lamp off and reads it back.
    python lamplog.py off              the lamp's plug off, read back
    python lamplog.py load SECONDS     a GPU load: candidate 22's stack render of session 1's kept capture, again
                                       and again until SECONDS pass (the last one stopped); marks to load.jsonl
The camera's plug is never switched. No address, key or network name is printed or logged.
"""
import ctypes
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402  (plug identities and addresses; nothing of them printed)

S = pathlib.Path('C:/strehl-scratch/impl/qf-rigsessions/s2b')
S.mkdir(parents=True, exist_ok=True)
LOG = S / 'lamplog.jsonl'
LOAD = S / 'load.jsonl'
STOP = S / 'STOP-LOG'
CLI = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Strehl' / 'strehl-cli.exe'
CAPTURE = pathlib.Path('C:/strehl-scratch/impl/qf-rigsessions/s1/caps/stack-1797799379786-150415')


def rpc(role, method, params='', timeout=1.5):
    ip = bench.roles[role]['ip']
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen('http://%s/rpc/%s%s' % (ip, method, params), timeout=timeout) as r:
            return json.load(r), round((time.perf_counter() - t0) * 1000), None
    except Exception as e:  # noqa: BLE001
        return None, round((time.perf_counter() - t0) * 1000), type(e).__name__


def ident(role):
    info, _, err = rpc(role, 'Shelly.GetDeviceInfo', timeout=5)
    if not info or info.get('id') != bench.roles[role]['id']:
        raise RuntimeError('the %s plug did not answer with its id (%s)' % (role, err))


def switch(op, minutes=None):
    ident('light')
    q = '?id=0&on=%s' % ('true' if op == 'on' else 'false')
    if op == 'on':
        q += '&toggle_after=%d' % int(float(minutes) * 60)
    r, ms, err = rpc('light', 'Switch.Set', q, timeout=5)
    time.sleep(1.5)
    st, _, err2 = rpc('light', 'Switch.GetStatus', '?id=0', timeout=5)
    out = {'local': time.strftime('%H:%M:%S'), 'op': op, 'set_error': err, 'output': (st or {}).get('output'),
           'watts': (st or {}).get('apower'), 'timer_duration': (st or {}).get('timer_duration'),
           'timer_started_at': (st or {}).get('timer_started_at')}
    with (S / 'switches.jsonl').open('a') as f:
        f.write(json.dumps(out) + '\n')
    print(json.dumps(out))
    return out


class CPU:
    def __init__(self):
        self.last = self.times()

    @staticmethod
    def times():
        i, k, u = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        return i.value, k.value + u.value

    def load(self):
        i, t = self.times()
        di, dt = i - self.last[0], t - self.last[1]
        self.last = (i, t)
        return round(100.0 * (1 - di / dt), 1) if dt else None


def gpu():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,power.draw', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=3)
        u, p = r.stdout.strip().split(',')[:2]
        return float(u), float(p)
    except Exception:  # noqa: BLE001
        return None, None


def log(max_min, turn_off=True):
    end = time.time() + float(max_min) * 60
    cpu = CPU()
    last_cam = 0
    with LOG.open('a') as f:
        f.write(json.dumps({'unix': time.time(), 'event': 'log begins'}) + '\n')
    while time.time() < end and not STOP.exists():
        t0 = time.time()
        st, ms, err = rpc('light', 'Shelly.GetStatus')
        sw = (st or {}).get('switch:0') or {}
        rec = {'unix': round(t0, 2), 'ok': st is not None, 'ms': ms, 'err': err, 'on': sw.get('output'),
               'v': sw.get('voltage'), 'a': sw.get('current'), 'w': sw.get('apower'),
               'tC': (sw.get('temperature') or {}).get('tC'), 'rssi': ((st or {}).get('wifi') or {}).get('rssi'),
               'cpu': cpu.load()}
        rec['gpu_util'], rec['gpu_w'] = gpu()
        if t0 - last_cam >= 60:
            cs, cms, cerr = rpc('camera', 'Shelly.GetStatus')
            csw = (cs or {}).get('switch:0') or {}
            rec['cam'] = {'ok': cs is not None, 'ms': cms, 'err': cerr, 'on': csw.get('output'), 'w': csw.get('apower'),
                          'v': csw.get('voltage'), 'rssi': ((cs or {}).get('wifi') or {}).get('rssi')}
            last_cam = t0
        with LOG.open('a') as f:
            f.write(json.dumps(rec) + '\n')
        while time.time() - t0 < 2.0:
            time.sleep(0.05)
    with LOG.open('a') as f:
        f.write(json.dumps({'unix': time.time(), 'event': 'log ends'}) + '\n')
    for _ in range(30 if turn_off else 0):     # the lamp off at the end, and read back; tried for a minute if the plug is unreachable
        try:
            o = switch('off')
            if o['output'] is False:
                break
        except Exception as e:  # noqa: BLE001
            print('off failed', repr(e)[:80])
        time.sleep(2)


def load(seconds):
    end = time.time() + float(seconds)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    # STREHL_WARPMAP must name an existing sidecar (a missing one is an error), so the cache directory alone
    # isolates the run, as the desktop's own render did in session 1
    env.update(STREHL_CACHE_DIR=str(S / 'cache'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
    (S / 'cache').mkdir(exist_ok=True)
    n = 0
    with LOAD.open('a') as f:
        f.write(json.dumps({'unix': time.time(), 'event': 'load begins'}) + '\n')
    while time.time() < end:
        p = subprocess.Popen([str(CLI), 'stack', str(CAPTURE), '--merge', 'pyramid', '--srgb', '--out',
                              str(S / ('load-%d.tiff' % n))], env=env, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        while p.poll() is None and time.time() < end:
            time.sleep(0.5)
        if p.poll() is None:
            p.kill()
            p.wait()
        n += 1
    with LOAD.open('a') as f:
        f.write(json.dumps({'unix': time.time(), 'event': 'load ends', 'renders': n}) + '\n')
    for x in S.glob('load-*.tiff'):
        x.unlink()
    print('load', seconds, 's,', n, 'renders')


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'on':
        switch('on', sys.argv[2])
    elif op == 'off':
        switch('off')
    elif op == 'log':
        log(sys.argv[2])
    elif op == 'readlog':      # reads only (the lamp already off): the same cadence, no switch request
        LOG = S / 'readlog-lamp-off.jsonl'
        log(sys.argv[2], turn_off=False)
    elif op == 'load':
        load(sys.argv[2])
