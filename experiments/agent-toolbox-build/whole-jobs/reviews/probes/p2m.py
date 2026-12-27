from kitm import *
import psutil
# (1) a lane's wrapper holds a small slot and starts a program that opens a new place (its child asks for a whole turn)
c = Case('parent'); L = str(c.log); J = str(G / 'job.py')
child = '|'.join([sys.executable, '-B', J, 'G:\\strehl-work\\tb-review-whole\\mend', 'whole', 'INNER', '1', L, 'SETTLE_S=12', 'BACK_S=15', 'AGAIN_S=5', 'SAY_S=3'])
c.go('old', 'pace', 'wrapper', .1, child=child)
c.until(lambda: c.saw('in', 'wrapper')); t0 = time.time(); up = 0; seen = []; last = None
c.go('G:\\strehl-work\\tb-review-whole\\mend', 'pace', 'other', .3, times=40)
while time.time() - t0 < 75:
    f = (c.d / 'quiet.flag').exists()
    if f != last: seen.append((round(time.time() - t0, 1), 'sign up' if f else 'sign down')); last = f
    up += f * .1; time.sleep(.1)
print('sign', seen, 'stood %.0f of 75 s' % up); print('inner in?', c.saw('in', 'INNER')); print(c.out('wrapper')[-1500:])
kids = psutil.Process(c.ps['wrapper'].pid).children(recursive=True); c.stop(); [k.kill() for k in kids]
time.sleep(4); print('left', c.left())
