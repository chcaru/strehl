"""register, groundfit and groundlook for one more master in one run: python ground3.py <run name> <HDR export> <recipe in> <recipe out> <label>"""
import pathlib
import subprocess
import sys

S = pathlib.Path(__file__).parent
W = 'C:/strehl-scratch/impl/qf-javanicafinish/'
run, hdr, rin, rout, label = sys.argv[1:]
reg = W + 'work/reg-%s.json' % run


def go(*a):
    print('>', *a[:2], flush=True)
    subprocess.run([sys.executable, '-B', str(S / a[0]), *a[1:]])          # one step's failure does not cost the others their turn


go('register.py', W + 'work/p1-HDR.npy', hdr, reg)
go('groundfit.py', W + 'runs/p1/master.tiff')
go('groundfit.py', W + 'runs/%s/master.tiff' % run, rin, rout, reg)
go('groundlook.py', str(S.parent / 'crops'), 'one pass=' + W + 'runs/p1', '%s=%sruns/%s=%s' % (label, W, run, reg))
