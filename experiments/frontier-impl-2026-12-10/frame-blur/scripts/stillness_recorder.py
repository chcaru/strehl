"""Stillness recorder for the rig test: how much the magnified live view moves, at RAW scale, before a RAW is shot.

  Live:    python stillness_recorder.py live --url http://<host>:<port> --key-file <file with the pairing key>
                 [--seconds 20] [--ratio max] [--x 320 --y 240] [--observe-only] [--save <folder>] [--out <json>]
  Offline: python stillness_recorder.py frames <folder of still-<seconds>.jpg and still.json> [--out <json>]

Live mode talks to the capture host's own web API, as the earlier rig scripts did (`experiments/sony-a7cr-2026-11-13/
deploy.py`): GET /api/state, POST /api/command {"op": "magnify", "ratio", "x", "y"}, GET /api/preview (the live JPEG;
`preview.generation` in the state counts frames). It reads the key from the file it is given and nothing else of
the owner's. Unless --observe-only, it sets the camera's largest magnifier (or --ratio) at (--x, --y) on the live
frame's 640 x 480 grid, waits until the state reports it, records for --seconds, and puts the magnifier back. It
refuses to start while the host is busy or not editable (a capture or calibration running); it never powers, holds,
focuses or shoots. --save writes the frames as `still-<seconds>.jpg` with `still.json` ({"ratio": R}), the layout
the product's own ignored test reads (`capture-stillness.rs`, `stillness_on_the_rigs_frames`, STREHL_RIG_STILL),
so the same frames can be judged by the product's estimator too.

The estimator (in the spirit of `crates/strehl-ui/src/capture-stillness.rs`, rewritten in Python):
- each frame's luma registered against the first frame: phase correlation over the whole frame for the start,
  then Gauss-Newton with a gain and an offset (live view's brightness steps out) for the sub-pixel shift; a frame
  whose four quarters (phase correlation each) disagree with the whole by more than half a live pixel is left out
  and counted;
- live pixels to RAW pixels: k = 9504 / live width / (ratio / 10) for the A7CR (`sensor_px_per_live_px`; MEASURED
  there: 9.285 unmagnified, about 1 at 9.3x); --sensor-width for another camera;
- after removing a straight-line drift (reported apart, in px a minute): rms and peak-to-peak along x and y, the
  principal direction of the motion (degrees; 90 = the sensor's y, as in this lane's record), the rms over the
  principal axis and across it, the movement over spans of 0.2 to 8 s (rms of the change over that span), and the
  spectrum of the displacement along the principal axis (resampled to a uniform rate, Hann, one-sided amplitude per
  frequency bin up to half the frame rate) with its strongest peak;
- a verdict line: "still" when the rms over the principal axis is under 0.15 RAW px and no span up to 1 s moves by
  more than 0.25 px; "moving" otherwise. These limits are this script's, set from the slide study's frozen RAWs
  (0.15 to 0.21 px over 0.4 to 2.4 s) and are for the rig test to revise, not a product setting.

What this cannot know without the camera: the live view's real frame rate and latency (frames arrive as the host
fetches them), whether live view shows a vibration the RAWs show (the slide study found live view reads vertical
motion about twice the frozen RAWs, cause not established), the stream's JPEG quality, and the magnifier's
behaviour near the frame's edges (the camera clamps its centre there).
"""
import argparse
import io
import json
import pathlib
import sys
import time
import uuid

import numpy as np
from PIL import Image


# ---- the estimator ----

def luma(img):
    a = np.asarray(img.convert('L'), np.float64)
    return a


def _corr_peak(a, b):
    A = np.fft.fft2(a)
    B = np.fft.fft2(b)
    r = A * np.conj(B)
    r /= np.maximum(np.abs(r), 1e-12)
    c = np.fft.ifft2(r).real
    h, w = c.shape
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def sub(v0, v1, v2):
        d = v0 - 2 * v1 + v2
        return 0.0 if d == 0 else 0.5 * (v0 - v2) / d
    dy = iy + sub(c[(iy - 1) % h, ix], c[iy, ix], c[(iy + 1) % h, ix])
    dx = ix + sub(c[iy, (ix - 1) % w], c[iy, ix], c[iy, (ix + 1) % w])
    if dy > h / 2:
        dy -= h
    if dx > w / 2:
        dx -= w
    return dx, dy


def prepare(a):
    a = a - a.mean()
    return a * np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))


def _refine(ref, mov, dx, dy, iters=3):
    """Gauss-Newton on the whole frame from the phase-correlation estimate: mov shifted back by (dx, dy) (a Fourier
    shift) against ref, with a gain and an offset (live view steps its brightness), over the frame less a 24 px
    border. Phase correlation's parabola alone pulls sub-pixel shifts toward whole pixels (the synthetic test of
    round 4: a 0.3 px rms motion read 0.22)."""
    h, w = ref.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    M = np.fft.fft2(mov - mov.mean())
    b = 24
    r = (ref - ref.mean())[b:-b, b:-b].ravel()
    for _ in range(iters):
        ph = np.exp(2j * np.pi * (fx * dx + fy * dy))
        m = np.fft.ifft2(M * ph).real
        gx = np.fft.ifft2(M * ph * (2j * np.pi * fx)).real
        gy = np.fft.ifft2(M * ph * (2j * np.pi * fy)).real
        mm, gxx, gyy = (a[b:-b, b:-b].ravel() for a in (m, gx, gy))
        # model: r = g * (m + gx * ddx + gy * ddy) + c  (small step), solved for g, g*ddx, g*ddy, c
        A = np.stack([mm, gxx, gyy, np.ones_like(mm)], 1)
        sol, *_ = np.linalg.lstsq(A, r, rcond=None)
        g = sol[0] if abs(sol[0]) > 1e-9 else 1e-9
        ddx, ddy = sol[1] / g, sol[2] / g
        dx, dy = dx + ddx, dy + ddy
        if abs(ddx) < 1e-3 and abs(ddy) < 1e-3:
            break
    return dx, dy


def register(ref, mov):
    """Shift (dx, dy) of `mov` against `ref` in live pixels, and the largest disagreement of the four quarters with
    the whole (each quarter by phase correlation alone)."""
    dx, dy = _corr_peak(prepare(mov), prepare(ref))
    dx, dy = _refine(ref, mov, dx, dy)
    h, w = ref.shape
    worst = 0.0
    for y0, y1 in ((0, h // 2), (h // 2, h)):
        for x0, x1 in ((0, w // 2), (w // 2, w)):
            qx, qy = _corr_peak(prepare(mov[y0:y1, x0:x1]), prepare(ref[y0:y1, x0:x1]))
            worst = max(worst, float(np.hypot(qx - dx, qy - dy)))
    return float(dx), float(dy), worst


def analyse(times, frames, k, quarter_limit=0.5):
    t0 = times[0]
    ref = frames[0]
    t, p, left = [], [], 0
    for tt, f in zip(times, frames):
        if f.shape != ref.shape:
            left += 1
            continue
        dx, dy, worst = register(ref, f)
        if worst > quarter_limit:
            left += 1
            continue
        t.append(tt - t0)
        p.append((dx * k, dy * k))
    t = np.array(t)
    p = np.array(p)
    if len(t) < 8:
        return dict(frames=len(frames), registered=len(t), left_out=left, error='too few frames registered')
    # drift: a straight line per axis
    A = np.vstack([t, np.ones_like(t)]).T
    cx = np.linalg.lstsq(A, p[:, 0], rcond=None)[0]
    cy = np.linalg.lstsq(A, p[:, 1], rcond=None)[0]
    r = p - np.outer(t, [cx[0], cy[0]]) - [cx[1], cy[1]]
    cov = np.cov(r.T)
    ev, evec = np.linalg.eigh(cov)
    u = evec[:, 1]
    ang = float(np.degrees(np.arctan2(u[1], u[0])) % 180)
    along = r @ u
    across = r @ evec[:, 0]
    spans = {}
    for s in (0.2, 0.5, 1.0, 2.0, 4.0, 8.0):
        d = []
        for i, ti in enumerate(t):
            j = np.searchsorted(t, ti + s)
            if j < len(t) and abs(t[j] - ti - s) < 0.5 * s + 0.05:
                d.append(np.hypot(*(r[j] - r[i])))
        if len(d) >= 4:
            spans['%.1f' % s] = float(np.sqrt(np.mean(np.square(d))))
    fps = (len(t) - 1) / (t[-1] - t[0])
    n = int(2 ** np.floor(np.log2(len(t))))
    tu = np.linspace(t[0], t[-1], n)
    au = np.interp(tu, t, along)
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft((au - au.mean()) * win)) * 2 / win.sum()
    fr = np.fft.rfftfreq(n, d=(tu[1] - tu[0]))
    i = int(np.argmax(spec[1:]) + 1)
    rms_along = float(np.sqrt(np.mean(along ** 2)))
    still = rms_along < 0.15 and all(v <= 0.25 for s, v in spans.items() if float(s) <= 1.0)
    return dict(
        frames=len(frames), registered=int(len(t)), left_out=left, seconds=float(t[-1]), frame_rate=float(fps),
        sensor_px_per_live_px=k,
        drift_px_per_min=[float(cx[0] * 60), float(cy[0] * 60)],
        rms_xy=[float(np.sqrt(np.mean(r[:, 0] ** 2))), float(np.sqrt(np.mean(r[:, 1] ** 2)))],
        peak_to_peak_xy=[float(np.ptp(r[:, 0])), float(np.ptp(r[:, 1]))],
        direction_deg=ang, rms_along=rms_along, rms_across=float(np.sqrt(np.mean(across ** 2))),
        movement_over_span=spans,
        spectrum=dict(freq_hz=[float(x) for x in fr], amplitude_px=[float(x) for x in spec],
                      peak_hz=float(fr[i]), peak_px=float(spec[i])),
        verdict='still' if still else 'moving')


def sentence(res):
    if 'error' in res:
        return 'Stillness: ' + res['error']
    s = res['movement_over_span']
    return ('%s: %.2f px rms along %.0f deg (90 = sensor y), %.2f across; x %.2f / y %.2f rms; peak %.1f Hz; '
            'moves %s px over %s s; drift %.2f / %.2f px a minute; %d of %d frames, %.1f a second' % (
                res['verdict'].upper(), res['rms_along'], res['direction_deg'], res['rms_across'], res['rms_xy'][0],
                res['rms_xy'][1], res['spectrum']['peak_hz'], ' / '.join('%.2f' % v for v in s.values()),
                ' / '.join(s.keys()), res['drift_px_per_min'][0], res['drift_px_per_min'][1], res['registered'],
                res['frames'], res['frame_rate']))


# ---- offline ----

def from_folder(folder):
    folder = pathlib.Path(folder)
    ratio = json.loads((folder / 'still.json').read_text())['ratio']
    files = sorted(folder.glob('still-*.jpg'), key=lambda p: float(p.stem[6:]))
    times = [float(p.stem[6:]) for p in files]
    frames = [luma(Image.open(p)) for p in files]
    return times, frames, ratio


# ---- live ----

class Host:
    def __init__(self, url, key):
        import requests
        self.rq = requests
        self.url = url.rstrip('/')
        self.auth = {'Authorization': 'Bearer ' + key}

    def state(self):
        r = self.rq.get(self.url + '/api/state', headers=self.auth, timeout=8)
        r.raise_for_status()
        return r.json()

    def command(self, op, **values):
        s = self.state()
        r = self.rq.post(self.url + '/api/command', headers=self.auth, json={
            'id': str(uuid.uuid4()), 'camera_revision': s['camera_revision'], 'plan_revision': s['plan_revision'],
            'sequence_id': s['sequence_id'], 'command': {'op': op, **values}}, timeout=8)
        r.raise_for_status()
        return r.json()

    def preview(self):
        r = self.rq.get(self.url + '/api/preview', headers=self.auth, timeout=8)
        if r.status_code == 204:
            return None, None
        r.raise_for_status()
        return int(r.headers.get('x-preview-generation', '-1')), r.content


def live(a):
    key = pathlib.Path(a.key_file).read_text().strip()
    h = Host(a.url, key)
    s = h.state()
    if s.get('busy') or not s.get('editable', False):
        sys.exit('The host is busy or not editable (a capture or calibration is running); not starting.')
    before = s.get('magnifier_current')
    ratio = None
    if not a.observe_only:
        ratios = s.get('magnifier_ratios') or []
        if not ratios:
            sys.exit('This camera offers no magnifier; use --observe-only.')
        ratio = max(ratios) if a.ratio == 'max' else int(a.ratio)
        h.command('magnify', ratio=ratio, x=a.x, y=a.y)
        t_end = time.time() + 15
        while time.time() < t_end and h.state().get('magnifier_current') != ratio:
            time.sleep(0.2)
        if h.state().get('magnifier_current') != ratio:
            sys.exit('The camera did not set its magnifier.')
        time.sleep(1.0)
    else:
        ratio = before or 0
    save = pathlib.Path(a.save) if a.save else None
    if save:
        save.mkdir(parents=True, exist_ok=True)
        (save / 'still.json').write_text(json.dumps({'ratio': ratio}))
    times, frames, last = [], [], None
    t0 = time.time()
    try:
        while time.time() - t0 < a.seconds:
            g, jpeg = h.preview()
            if jpeg is None or g == last:
                time.sleep(0.01)
                continue
            last = g
            t = time.time() - t0
            img = Image.open(io.BytesIO(jpeg))
            frames.append(luma(img))
            times.append(t)
            if save:
                (save / ('still-%.3f.jpg' % t)).write_bytes(jpeg)
    finally:
        if not a.observe_only and before is not None and before != ratio:
            try:
                h.command('magnify', ratio=int(before), x=a.x, y=a.y)
            except Exception as e:  # report, never hide
                print('Could not put the magnifier back:', e, file=sys.stderr)
    return times, frames, ratio


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='mode', required=True)
    lv = sub.add_parser('live')
    lv.add_argument('--url', required=True)
    lv.add_argument('--key-file', required=True)
    lv.add_argument('--seconds', type=float, default=20.0)
    lv.add_argument('--ratio', default='max')
    lv.add_argument('--x', type=int, default=320)
    lv.add_argument('--y', type=int, default=240)
    lv.add_argument('--observe-only', action='store_true')
    lv.add_argument('--save')
    lv.add_argument('--sensor-width', type=float, default=9504.0)
    lv.add_argument('--out')
    fr = sub.add_parser('frames')
    fr.add_argument('folder')
    fr.add_argument('--sensor-width', type=float, default=9504.0)
    fr.add_argument('--out')
    a = ap.parse_args()
    if a.mode == 'live':
        times, frames, ratio = live(a)
    else:
        times, frames, ratio = from_folder(a.folder)
    if not frames:
        sys.exit('No frames.')
    k = a.sensor_width / frames[0].shape[1] / max(1.0, ratio / 10.0)
    res = analyse(times, frames, k)
    res['ratio'] = ratio
    print(sentence(res))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
