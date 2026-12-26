"""Score an engine switch against the default on a named stack (T2 of the 2026-11-28 survey).

  python scripts/second-subject.py STACK --switch NAME=VALUE [--switch NAME=VALUE ...]
         --out DIR [--fold gpu|cpu|both] [--cli PATH] [--keep] [--shared-cache]

For each fold asked (GPU: STREHL_GPU_FOLD=auto, what the desktop sets; CPU:
STREHL_GPU_FOLD=off) and each arm (the default, then the default with the switches),
renders the stack three times with the engine (`stack --merge pyramid --srgb
--linear-master`, STREHL_PIXEL_SHIFT=remosaic as the desktop sets it, every other
STREHL_* removed): the whole stack, then its odd and even frames
(STREHL_FRAME_PARITY). Each arm gets its own engine cache (STREHL_CACHE_DIR under
DIR) unless --shared-cache: a cached alignment map pins its resampler, so a switch
that touches the gather must not share one. Renders run at below-normal priority.

Then the half-stack instrument on each channel of the linear masters, 256 px tiles,
five bands (cycles per output px): noise power N = power of (odd - even) / 2, signal
power S = power of (odd + even) / 2 minus N. The FLAT-GROUND CONTROL runs first: on
the darkest fifth of tiles with the least mid-band power, S/N must stay under
--control-limit (default 0.5) in every band in both arms, or the comparison is
refused (the instrument would be inventing signal there). Reported per band: median
over tiles of switch/default for N (ground and subject) and for S (subject tiles
with S > N), and S/N per arm.

Writes DIR/report.json and DIR/report.md, and the engine logs. Wall times are
recorded with the machine's CPU load sampled for 6 s before each render; they are
evidence only when that load is low (AGENTS.md: record host load for timings). The
TIFFs are deleted after reading unless --keep: they are about 0.5 GB a render.

Then red's and blue's placement against green on each arm's full linear master
(phase correlation over 0.03-0.32 cycles/px on subject tiles whose correlation peak
clears --min-peak, a perfect match reading 1; an unrelated tile read 0.046), the
median and p90 offset and the median by distance from the centre. Each run checks
the estimator: green against itself, and two planted shifts (in synthetic tests it
recovered 0.25/-0.40 px as 0.22/-0.37 and 1.50/0.75 as 1.50/0.78: a bias of a few
hundredths toward whole pixels). Colour content that differs between channels at an
edge also moves the estimate; compare arms, not absolute values. --reuse scores
TIFFs kept by an earlier --keep run.

Blind spots (project notes): "signal" also counts sensor pattern and anything else
the halves share; content sharp in one plane only differs between the halves and
reads as noise. One stack is one subject: name the stack in what you conclude.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np
import tifffile

T = 256
BANDS = [(0.03, 0.08), (0.08, 0.16), (0.16, 0.24), (0.24, 0.32), (0.32, 0.45)]


def cpu_load_sampler(stop, samples, pid_holder):
    """Samples the machine's CPU busy share (Windows `typeperf`-free: GetSystemTimes)."""
    if os.name != 'nt':
        return
    import ctypes

    class FT(ctypes.Structure):
        _fields_ = [('lo', ctypes.c_uint32), ('hi', ctypes.c_uint32)]

    def times():
        i, k, u = FT(), FT(), FT()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        v = lambda f: (f.hi << 32) | f.lo  # noqa: E731
        return v(i), v(k) + v(u)

    prev = times()
    while not stop.is_set():
        time.sleep(2.0)
        now = times()
        idle, total = now[0] - prev[0], now[1] - prev[1]
        if total > 0:
            samples.append(1.0 - idle / total)
        prev = now


def render(cli, stack, out, label, env_extra, cache):
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache)})
    env.update(env_extra)
    tiff = out / (label + '.tiff')
    master = out / (label + '-master.tiff')
    cmd = [str(cli), 'stack', str(stack), '--merge', 'pyramid', '--srgb', '--out', str(tiff),
           '--linear-master', str(master)]
    # The machine's load from other work, sampled for 6 s before the render
    # (sampled during it, the render's own load would be counted).
    stop, samples = threading.Event(), []
    sampler = threading.Thread(target=cpu_load_sampler, args=(stop, samples, None), daemon=True)
    sampler.start()
    time.sleep(6.5)
    stop.set()
    sampler.join()
    t0 = time.time()
    with open(out / (label + '.log'), 'wb') as log:
        log.write((' '.join(cmd) + '\n' + ' '.join(f'{k}={v}' for k, v in sorted(env.items())
                                                   if k.startswith('STREHL_')) + '\n').encode())
        log.flush()
        p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                           creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    wall = time.time() - t0
    if p.returncode != 0:
        raise SystemExit(f'{label}: engine exit {p.returncode}; see {out / (label + ".log")}')
    print(f'{label}: {wall:.1f} s', flush=True)
    return {'label': label, 'wall_s': round(wall, 1),
            'machine_busy_before': round(float(np.median(samples)), 3) if samples else None}


fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
radius = np.hypot(fy, fx)
masks = [(radius >= lo) & (radius < hi) for lo, hi in BANDS]
window = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
wnorm = float((window ** 2).sum())


def band_power(tile):
    f = np.fft.fft2((tile - tile.mean()) * window)
    p = (f.real ** 2 + f.imag ** 2) / wnorm
    return np.array([p[m].mean() for m in masks])


def halves(out, label, ch=1):
    g = lambda part: np.ascontiguousarray(  # noqa: E731
        tifffile.imread(out / f'{label}-{part}-master.tiff')[..., ch], dtype=np.float32)
    o, e = g('odd'), g('even')
    s, d = (o + e) / 2, (o - e) / 2
    del o, e
    h, w = s.shape
    tiles = []
    for y in range(0, h - T + 1, T):
        for x in range(0, w - T + 1, T):
            ts, td = s[y:y + T, x:x + T], d[y:y + T, x:x + T]
            tiles.append((float(ts.mean()), float(ts.max()), band_power(ts), band_power(td)))
    return tiles


def compare(a, b, control_limit):
    mean = np.array([t[0] for t in a])
    peak = np.array([t[1] for t in a])
    mid = np.array([t[2][1] for t in a])
    dark = mean <= np.percentile(mean, 20)
    ground = dark & (mid <= np.median(mid[dark]))
    subject = (mean > np.median(mean)) & (peak < 0.8 * peak.max())
    na, nb = np.array([t[3] for t in a]), np.array([t[3] for t in b])
    sa, sb = np.array([t[2] for t in a]) - na, np.array([t[2] for t in b]) - nb
    control, bands = [], []
    for i, (lo, hi) in enumerate(BANDS):
        okg = ground & (na[:, i] > 0) & (nb[:, i] > 0)
        cg = (float(np.median(sa[okg, i] / na[okg, i])), float(np.median(sb[okg, i] / nb[okg, i])))
        control.append({'cycles_per_px': [lo, hi], 'ground_SN_default': cg[0], 'ground_SN_switch': cg[1],
                        'pass': bool(max(cg) < control_limit)})
        oks = subject & (na[:, i] > 0) & (nb[:, i] > 0)
        sig = oks & (sa[:, i] > na[:, i])
        bands.append({
            'cycles_per_px': [lo, hi],
            'ground_noise_switch_over_default': float(np.median(nb[okg, i] / na[okg, i])),
            'subject_noise_switch_over_default': float(np.median(nb[oks, i] / na[oks, i])),
            'subject_signal_switch_over_default': (float(np.median(sb[sig, i] / sa[sig, i]))
                                                   if sig.sum() > 10 else None),
            'subject_SN_default': float(np.median(sa[oks, i] / na[oks, i])),
            'subject_SN_switch': float(np.median(sb[oks, i] / nb[oks, i])),
            'subject_tiles_with_signal': int(sig.sum()),
        })
    return {'tiles': len(a), 'ground_tiles': int(ground.sum()), 'subject_tiles': int(subject.sum()),
            'control': control, 'control_passed': all(c['pass'] for c in control), 'bands': bands}


REG_BAND = (0.03, 0.32)
reg_mask = (radius >= REG_BAND[0]) & (radius < REG_BAND[1])


def offset(a, b):
    """Where `b`'s structure lies against `a`'s, (dy, dx) in px, and the peak height: phase
    correlation limited to REG_BAND, the peak refined by a parabola on each axis."""
    fa = np.fft.fft2((a - a.mean()) * window)
    fb = np.fft.fft2((b - b.mean()) * window)
    r = np.conj(fa) * fb
    r = np.where(reg_mask, r / (np.abs(r) + 1e-20), 0)
    c = np.fft.ifft2(r).real
    c *= T * T / max(int(reg_mask.sum()), 1)  # a perfect match reads 1
    y, x = np.unravel_index(int(np.argmax(c)), c.shape)

    def refine(m, p, n):
        d = m - 2 * p + n
        return 0.0 if d >= 0 else 0.5 * (m - n) / d

    dy = y + refine(c[y - 1, x], c[y, x], c[(y + 1) % T, x])
    dx = x + refine(c[y, x - 1], c[y, x], c[y, (x + 1) % T])
    wrap = lambda v: v - T if v > T / 2 else v  # noqa: E731
    return wrap(dy), wrap(dx), float(c[y, x])


def fourier_shift(tile, dy, dx):
    f = np.fft.fft2(tile)
    return np.fft.ifft2(f * np.exp(-2j * np.pi * (fy * dy + fx * dx))).real.astype(np.float32)


def registration(out, label, min_peak):
    """Red's and blue's placement against green, on the full render's linear master (the
    cross-channel check the half-stack instrument cannot make: it scores each channel
    against itself). Subject tiles (as `compare` picks them) whose correlation peak
    clears `min_peak`; by distance from the image centre in thirds of the half-diagonal,
    since lateral colour grows with it. Exercised every run: green against itself must
    read 0, and a known shift planted in a green tile must come back."""
    m = tifffile.imread(out / f'{label}-master.tiff')
    h, w = m.shape[:2]
    planes = [np.ascontiguousarray(m[..., c], dtype=np.float32) for c in range(3)]
    del m
    g = planes[1]
    means = []
    for y in range(0, h - T + 1, T):
        for x in range(0, w - T + 1, T):
            t = g[y:y + T, x:x + T]
            means.append((y, x, float(t.mean()), float(t.max())))
    mean = np.array([v[2] for v in means])
    peak = np.array([v[3] for v in means])
    keep = (mean > np.median(mean)) & (peak < 0.8 * peak.max())
    half_diag = float(np.hypot(h / 2, w / 2))
    rows = {'red': [], 'blue': []}
    check = None
    for (y, x, _, _), k in zip(means, keep):
        if not k:
            continue
        tg = g[y:y + T, x:x + T]
        if check is None:
            self_dy, self_dx, _ = offset(tg, tg)
            planted = [(0.25, -0.4), (1.5, 0.75)]
            back = [offset(tg, fourier_shift(tg, *s))[:2] for s in planted]
            check = {'green_vs_green_px': [round(float(self_dy), 4), round(float(self_dx), 4)],
                     'planted_px': planted, 'recovered_px': [[round(float(a), 3), round(float(b), 3)] for a, b in back]}
        r = float(np.hypot(y + T / 2 - h / 2, x + T / 2 - w / 2)) / half_diag
        for name, ch in (('red', 0), ('blue', 2)):
            dy, dx, p = offset(tg, planes[ch][y:y + T, x:x + T])
            if p >= min_peak:
                rows[name].append((r, dy, dx))
    result = {'tiles_considered': int(keep.sum()), 'min_peak': min_peak, 'self_check': check}
    for name, v in rows.items():
        if not v:
            result[name] = None
            continue
        a = np.array(v)
        mag = np.hypot(a[:, 1], a[:, 2])
        thirds = []
        for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01)):
            s = (a[:, 0] >= lo) & (a[:, 0] < hi)
            thirds.append(round(float(np.median(mag[s])), 3) if s.sum() >= 5 else None)
        result[name] = {'tiles': len(v), 'median_px': round(float(np.median(mag)), 3),
                        'p90_px': round(float(np.percentile(mag, 90)), 3),
                        'median_by_radius_third_px': thirds}
    return result


def markdown(report):
    lines = [f"# {report['stack']}", '', f"Switches: {', '.join(report['switches'])}", '']
    for fold, r in report['folds'].items():
        lines += [f'## {fold} fold', '']
        lines += ['| Render | Wall s | Machine busy before it |', '| --- | --- | --- |']
        for t in r['timings']:
            lines.append(f"| {t['label']} | {t['wall_s']} | {t['machine_busy_before']} |")
        for channel, c in r['comparison'].items():
            lines += ['', f"### {channel}", '', f"Flat-ground control ({c['ground_tiles']} tiles): "
                          f"{'passed' if c['control_passed'] else 'FAILED: comparison refused'}", '']
            lines += channel_table(c)
        reg = r.get('registration')
        if reg:
            lines += ['', '### Red and blue against green (full render)', '',
                      f"Self-check: green against green {reg['default']['self_check']['green_vs_green_px']} px; "
                      f"planted {reg['default']['self_check']['planted_px']}, recovered "
                      f"{reg['default']['self_check']['recovered_px']}.", '',
                      '| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |',
                      '| --- | --- | --- | --- | --- | --- |']
            for arm in ('default', 'switch'):
                for ch in ('red', 'blue'):
                    v = reg[arm][ch]
                    lines.append(f"| {arm} | {ch} | " + ('no tiles | | | |' if v is None else
                                 f"{v['tiles']} | {v['median_px']} | {v['p90_px']} | "
                                 f"{v['median_by_radius_third_px']} |"))
    return '\n'.join(lines) + '\n'


def channel_table(c):
    lines = ['| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | '
             'Subject S/N default | Subject S/N switch |', '| --- | --- | --- | --- | --- | --- |']
    for b in c['bands']:
        sig = b['subject_signal_switch_over_default']
        lines.append(f"| {b['cycles_per_px'][0]}-{b['cycles_per_px'][1]} | "
                     f"{b['ground_noise_switch_over_default']:.3f} | {b['subject_noise_switch_over_default']:.3f} | "
                     f"{'n/a' if sig is None else f'{sig:.3f}'} | {b['subject_SN_default']:.2f} | "
                     f"{b['subject_SN_switch']:.2f} |")
    lines.append('')
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('stack', type=pathlib.Path)
    ap.add_argument('--switch', action='append', required=True, help='NAME=VALUE, repeatable')
    ap.add_argument('--out', type=pathlib.Path, required=True)
    ap.add_argument('--fold', choices=['gpu', 'cpu', 'both'], default='both')
    ap.add_argument('--cli', type=pathlib.Path,
                    default=pathlib.Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/Strehl/strehl-cli.exe')
    ap.add_argument('--keep', action='store_true', help='keep the TIFFs')
    ap.add_argument('--shared-cache', action='store_true')
    ap.add_argument('--control-limit', type=float, default=0.5)
    ap.add_argument('--min-peak', type=float, default=0.15,
                    help='phase-correlation peak a tile needs for the red/blue placement')
    ap.add_argument('--reuse', action='store_true',
                    help='score TIFFs already in --out (kept with --keep) instead of rendering')
    a = ap.parse_args()
    switches = dict(s.split('=', 1) for s in a.switch)
    assert a.cli.is_file(), a.cli
    a.out.mkdir(parents=True, exist_ok=True)
    folds = {'gpu': 'auto', 'cpu': 'off'}
    report = {'stack': str(a.stack), 'switches': a.switch, 'cli': str(a.cli), 'folds': {}}
    for fold in (['gpu', 'cpu'] if a.fold == 'both' else [a.fold]):
        timings = []
        for arm, extra in (('default', {}), ('switch', switches)):
            cache = a.out / ('cache' if a.shared_cache else f'cache-{arm}')
            for part, parity in (('full', None), ('odd', 'odd'), ('even', 'even')):
                env = {'STREHL_GPU_FOLD': folds[fold], **extra}
                if parity:
                    env['STREHL_FRAME_PARITY'] = parity
                label = f'{fold}-{arm}' + ('' if part == 'full' else f'-{part}')
                if not a.reuse:
                    timings.append(render(a.cli, a.stack, a.out, label, env, cache))
        comparison = {name: compare(halves(a.out, f'{fold}-default', ch), halves(a.out, f'{fold}-switch', ch),
                                    a.control_limit)
                      for name, ch in (('red', 0), ('green', 1), ('blue', 2))}
        reg = {arm: registration(a.out, f'{fold}-{arm}', a.min_peak) for arm in ('default', 'switch')}
        report['folds'][fold] = {'timings': timings, 'comparison': comparison, 'registration': reg}
        if not a.keep:
            for p in a.out.glob(f'{fold}-*.tiff'):
                p.unlink()
    (a.out / 'report.json').write_text(json.dumps(report, indent=1))
    (a.out / 'report.md').write_text(markdown(report))
    print(markdown(report))
    if not a.keep:
        for c in a.out.glob('cache*'):
            shutil.rmtree(c, ignore_errors=True)
    return 0 if all(c['control_passed'] for f in report['folds'].values()
                    for c in f['comparison'].values()) else 1


if __name__ == '__main__':
    sys.exit(main())
