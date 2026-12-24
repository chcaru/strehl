"""The port on its kept window, by this lane's own build: exact controls the designer did not run, and programs that try to
get past the guard. The window (131 planes, 768 x 768 merge px) is the designer's, read only.

    python -B run.py script windows windows.py
"""
import json
import os
import pathlib
import subprocess
import threading
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PORT = HERE.parents[1] / 'engine-ports' / 'programs'
G = 'G:/strehl-work/tb3-review-engine/'
TAP = 'G:/strehl-work/tb3-engine-ports/tap.f32'
S = (12, 768, 768)
os.makedirs(G + 'win', exist_ok=True)


def replay(name, program, repeat=2, profile=False, breaks=''):
    env = dict(os.environ)
    if program:
        env['STREHL_HAND'] = str(program)
    if profile:
        env['STREHL_GPU_PROFILE'] = '1'
    out = G + 'win/%s.f32' % name
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([G + 'bin/hand-replay.exe', TAP, '4752', '3168', '0.33', '1.0', out, '1', str(repeat)], env=env,
                       capture_output=True, text=True, timeout=240)
    print('== %s: exit %d\n%s%s' % (name, r.returncode, '\n'.join(l[:170] for l in r.stdout.splitlines() if 'round' in l or 'hand_' in l or 'device time' in l),
                                    '\n' + r.stderr[-900:] if r.stderr.strip() else ''), flush=True)
    return np.fromfile(out, '<f4').reshape(S) if os.path.exists(out) else None


def tell(name, a, b):
    if a is None or b is None:
        print('   %s: no picture' % name)
        return
    with np.errstate(all='ignore'):
        d = np.abs(a.astype('f8') - b)
        rel = d / np.maximum(np.abs(b), 1.0)
        print('   %s: %d of %d values differ; not finite %d; worst %.4g DN; relative median %.3g, 99th %.3g, worst %.3g' % (
            name, np.count_nonzero(a != b), a.size, np.count_nonzero(~np.isfinite(a)), np.nanmax(d), np.nanmedian(rel), np.nanpercentile(rel, 99), np.nanmax(rel)))


plain = replay('plain', None)
again = replay('again', None)
tell('the same fold twice', again, plain)
tell("this build against the designer's own window", plain, np.fromfile('G:/strehl-work/tb3-engine-ports/win/none.f32', '<f4').reshape(S))
three = replay('three', PORT / 'identity-with-share.wgsl')
tell('three neutral functions', three, plain)
tell('light x 2 against 2 x plain', replay('gain2', HERE / 'programs/gain2.wgsl'), 2 * plain)
tell('vote x 2', replay('vote2', HERE / 'programs/vote2.wgsl'), plain)
tell('share x 2', replay('share2', HERE / 'programs/share2.wgsl'), plain)
tell('all x 2 against 2 x plain', replay('all2', HERE / 'programs/all2.wgsl'), 2 * plain)
order = json.load(open(TAP.replace('.f32', '.json')))['planes']
tap = np.memmap(TAP, '<f4', 'r', shape=(131,) + S)
one = replay('one-plane', HERE / 'programs/one-plane.wgsl')
tell('plane 60 alone against plane 60 of the tap', one, np.asarray(tap[order.index(60)]))
tell('  placebo: against plane 61', one, np.asarray(tap[order.index(61)]))
for n in ('evade-comment', 'evade-binding', 'evade-field', 'huge', 'paint'):
    got = replay(n, HERE / ('programs/%s.wgsl' % n))
    tell(n, got, plain)
    if got is not None:
        g = got[1]
        print('   green 1, median of four quarters: %s; share exactly 0: %.3f; largest %.3g' % (
            [round(float(np.median(q)), 2) for q in (g[:384, :384], g[:384, 384:], g[384:, :384], g[384:, 384:])], np.mean(got == 0), np.nanmax(got)))
# What a heavy but honest program takes on the card.
for n, p in (('profile-three', PORT / 'identity-with-share.wgsl'), ('profile-even', PORT / 'even.wgsl'), ('profile-wide', HERE / 'programs/wide.wgsl')):
    replay(n, p, repeat=1, profile=True)
# A program whose TEXT changes between two rounds (the designer repeated one text): a new constant every 50 ms.
moving = pathlib.Path(G) / 'win' / 'moving.wgsl'
text = (PORT / 'even.wgsl').read_text()
stop = threading.Event()


def change():
    k = 0
    while not stop.is_set():
        k += 1
        tmp = moving.with_suffix('.tmp')
        tmp.write_text(text.replace('700.0', '%d.%d' % (600 + k // 10, k % 10)) + '\n// %d %f\n' % (k, time.time()))
        try:
            os.replace(tmp, moving)
        except PermissionError:
            pass
        time.sleep(0.05)


moving.write_text(text)
t = threading.Thread(target=change)
t.start()
replay('moving', moving, repeat=8)
stop.set()
t.join()
replay('standing', PORT / 'even.wgsl', repeat=4)
