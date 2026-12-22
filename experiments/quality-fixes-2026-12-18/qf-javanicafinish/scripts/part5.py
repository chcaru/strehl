"""Part 5 in one run under the lock: python part5.py <u3|u3b|u3h>  (register, compare5, darknoise, bands)"""
import pathlib
import subprocess
import sys

S = pathlib.Path(__file__).parent
W = 'C:/strehl-scratch/impl/qf-javanicafinish/'
t = sys.argv[1]
folder, label, suf = {'u3': ('u3', 'three passes, 321 planes', ''), 'u3b': ('u3-nohl-kneeoff', 'three passes, no 0.6 s groups, roll-off off', 'b'),
                      'u3h': ('u3-hs', 'three passes, hot sites corrected', 'h')}[t]
h, m, g = W + 'runs/%s-HDR.avif' % t, W + 'runs/%s/master.tiff' % folder, W + 'work/reg-%s.json' % t
p, pm = W + 'work/p1-HDR.npy', W + 'runs/p1/master.tiff'


def run(*a):
    print('>', a[0], flush=True)
    subprocess.run([sys.executable, '-B', str(S / a[0]), *a[1:]], check=True)


run('register.py', p, h, g)
run('compare5.py', p, h, pm, m, g, str(S.parent / 'crops'), label, suf)
ground = ['flat-ground-right=9230,4700,256', 'flat-ground-low=6560,5820,384', 'flat-ground-top=1700,60,384']
run('bands.py', pm, m, g, *ground, 'flat-dark-wing=1100,4500,384')
run('bands.py', p, h, g, 'pits=600,1650,384', 'glints=5229,1725,384', 'eye=7480,880,384', 'eye-middle=7150,1150,384', 'dark-body=2400,3500,384', 'dark-pronotum=4800,2700,384')
run('darknoise.py', p, h)
run('period.py', pm, str(pathlib.Path(m).parent), g)
