"""The review's renders of question 1, one after another, each in its own turn of the queue: python steps.py

Arms: pass B thinned to every 6th and 12th plane, as the program does it by itself ("own": own alignment, restoration on, as the author's B and B3);
and B, B3, B6, B12 with the restoration off and every arm on pass B's own placements ("u")."""
import pathlib
import shutil
import subprocess
import sys

D = pathlib.Path(__file__).resolve().parent
S = pathlib.Path('C:/strehl-scratch/impl/qf-review-sternocera')
C = pathlib.Path('C:/strehl-scratch/impl/qf-sternocera/stage-c')
CAP = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798032169768-651'


def batch(name, *lines):
    p = S / (name + '.txt')
    p.write_text('\n'.join(lines) + '\n')
    if subprocess.run([sys.executable, '-I', str(D / 'render.py'), str(p)]).returncode:
        sys.exit(name + ' failed')


def infocus(work):
    m = [p for p in pathlib.Path(work).glob('*.warpmap.txt') if 'infocus' in p.read_text()]
    assert len(m) == 1, m
    return m[0]


def arm(tag, cap, out, *kv):
    batch(tag, ' '.join(['stack', tag, str(cap), (S / 'out' / out).as_posix(), *kv]))
    (S / 'out' / out / 'result.tiff').unlink(missing_ok=True)


def shared(n, own):
    o = S / 'maps' / ('B%d-placed-as-B.txt' % n)
    subprocess.run([sys.executable, '-I', str(D / 'thinmap.py'), str(C / 'maps/B.txt'), str(own), str(n), str(o)], check=True)
    return 'MAP_FROM=' + o.as_posix()


OFF = 'STREHL_OPTICAL_RESTORE=off'
for n in (12, 6):
    cap = S / 'in' / ('B%d' % n)
    if not cap.exists():
        subprocess.run([sys.executable, '-I', str(D / 'join.py'), 'thin', str(cap), CAP, str(n)], check=True)
    arm('B%d' % n, cap.as_posix(), 'B%d' % n)
    arm('B%du' % n, cap.as_posix(), 'B%du' % n, shared(n, infocus(S / 'work' / ('B%d' % n))), OFF)
    shutil.rmtree(cap)
arm('B3u', (C / 'in/B3').as_posix(), 'B3u', shared(3, infocus(C / 'work/B3')), OFF)
arm('Bu', CAP, 'Bu', 'MAP_FROM=' + (C / 'maps/B.txt').as_posix(), OFF)
print('all done')
