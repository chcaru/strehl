"""Several small things in one turn of the graphics card. Run by render.py's `script` job, which holds the lock.

    windows                      every window program played on the tap, with times
    develop <master> <out> ...   pairs: one recipe for all of them
"""
import os
import pathlib
import subprocess
import sys
import time

G = 'G:/strehl-work/tb3-engine-ports/'
HERE = pathlib.Path(__file__).resolve().parent
REPLAY = G + 'target/release/examples/hand-replay.exe'
CLI = G + 'target/release/strehl-cli.exe'
RECIPE = 'C:/strehl-scratch/impl/qf-sternocera/stage-c/recipes/A-e3.json'
SURFACE = 'SURFACE=' + G + 'fields/surface.npy'


def replay(name, program, fields='', every=1, repeat=3, limit=120, profile=False):
    env = dict(os.environ)
    if profile:
        env['STREHL_GPU_PROFILE'] = '1'
    if program:
        env['STREHL_HAND'] = str(HERE / 'programs' / (program + '.wgsl'))
    if fields:
        env['STREHL_HAND_FIELDS'] = fields
    out = G + 'win/%s.f32' % name
    os.makedirs(G + 'win', exist_ok=True)
    t = time.time()
    r = subprocess.run([REPLAY, G + 'tap.f32', '4752', '3168', '0.33', '1.0', out, str(every), str(repeat)], env=env,
                       capture_output=True, text=True, timeout=limit)
    print('== %s: exit %d, whole process %.2f s\n%s%s' % (name, r.returncode, time.time() - t, r.stdout, r.stderr[-1500:]),
          flush=True)


def main():
    kind = sys.argv[1]
    if kind == 'windows':
        replay('none', None)
        for p in ('identity-with-share', 'identity', 'squeeze', 'even', 'bad-nonsense'):
            replay(p, p)
        for p in ('hairs', 'shell', 'bad-outside'):
            replay(p, p, SURFACE)
        replay('lantern', 'lantern')
        for p in ('lantern-held', 'spectrum'):
            replay(p, p, 'DEPTH=' + G + 'fields/depth.npy')
        replay('none-every4', None, every=4)
        for p, f in (('identity-with-share', ''), ('sheet', 'SHEET=' + G + 'fields/sheet.npy'), ('even', '')):
            replay('profile-' + p, p, f, repeat=1, profile=True)
    elif kind == 'glare':
        for p in ('held', 'even-held', 'calm'):
            replay(p, p, SURFACE)
        replay('held-depth', 'held-depth', 'DEPTH=' + G + 'fields/depth.npy')
        replay('dark', 'dark')
    elif kind == 'check':                   # does `share` do what it says? checkmean.py reads these
        for p in ('check-mean', 'check-edge'):
            replay(p, p, repeat=1)
    elif kind == 'develop':
        for master, out in zip(sys.argv[2::2], sys.argv[3::2]):
            os.makedirs(os.path.dirname(out), exist_ok=True)
            for ext, how in (('tif', ['--color-space', 'srgb']), ('jpg', ['--long-edge', '2000', '--sharpen-amount', '0.5', '--sharpen-radius',
                                                   '0.8', '--sharpen-threshold', '0.016', '--quality', '93'])):
                cmd = [CLI, 'develop', master, '--recipe', RECIPE, '--without-side-files', '--seed-ground-key', *how, '--out', out + '.' + ext]
                t = time.time()
                r = subprocess.run(cmd, capture_output=True, text=True)
                print('%s exit %d in %.1f s\n%s' % (' '.join(cmd), r.returncode, time.time() - t, r.stderr[-600:]), flush=True)
                if r.returncode:
                    sys.exit(1)


main()
