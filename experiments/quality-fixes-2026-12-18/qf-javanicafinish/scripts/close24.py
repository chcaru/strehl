"""The counts and pair crops that close parts 2 to 4, in one run under the lock: python close24.py"""
import pathlib
import subprocess
import sys

S = pathlib.Path(__file__).parent
W = 'C:/strehl-scratch/impl/qf-javanicafinish/'
C = str(S.parent / 'crops') + '/'
R = W + 'runs/'


def run(*a):
    print('>', ' '.join(str(v) for v in a[:1] + a[1:]).replace(str(S), ''), flush=True)
    subprocess.run([sys.executable, '-B', str(S / a[0]), *a[1:]], check=True)


def pair(name, size, scale, ev, at, *items):
    run('pairsheet.py', '%s%s_x%s_y%s_%dx%d.png' % (C, name, *at.split(','), size, scale), str(size), str(scale), str(ev), at, *items)


for z in ('HDR', 'Web'):
    run('seen.py', R + 'nohl-%s.avif' % z, R + 'nohl-kneeoff-%s.avif' % z, W + 'work/kneespots-pin.json')
    run('seen.py', R + 'p1-%s.avif' % z, R + 'nohl-%s.avif' % z, W + 'work/burnt-0.8.json')
key = ['key on=' + W + 'work/p1-HDR.npy', 'key at 0.85=' + R + 'key85-HDR.avif', '0.85, hard=' + R + 'key85hard-HDR.avif', 'key off=' + R + 'keyoff-HDR.avif']
for ev in (0, 2):
    pair('key-wing-%dstops' % ev, 400, 1, ev, '1745,3189', *key)
pair('key-antenna-edge-2stops', 400, 1, 2, '8560,5300', *key)
knee = ['roll-off on=' + R + 'nohl-HDR.avif', 'roll-off off=' + R + 'nohl-kneeoff-HDR.avif', 'with 0.6 s groups=' + W + 'work/p1-HDR.npy']
pair('rolloff-rim-tone', 400, 1, 'tone', '1950,1050', *knee)
for n, at in (('rim', '2190,1380'), ('rimtop', '2070,1230'), ('eye', '7409,1387'), ('wing', '1011,1724'), ('flake', '3210,5090'), ('hair', '5602,4818'), ('eyeedge', '7801,3661')):
    pair('rolloff-%s-tone' % n, 60, 6, 'tone', at, *knee)
