from kit import *
# memory that comes and goes (a file says how much), three small lanes at work: how long does the sign stand, and the longest gap between small starts?
pat, name = sys.argv[1], sys.argv[1]; c = Case('mem-' + name); sim = c.d / 'mem.txt'; sim.write_text('60 60')
tell = lambda g: (sim.with_suffix('.n').write_text(f'{g} {g}'), [None for _ in range(20) if not swap()])
def swap():
    try: sim.with_suffix('.n').replace(sim); return True
    except OSError: time.sleep(.01); return False
def say(g):
    sim.with_suffix('.n').write_text(f'{g} {g}')
    for _ in range(50):
        if swap(): return
for i in range(3): c.go('new' if i else 'old', 'pace', f's{i}', .5, times=400, need=1)
time.sleep(2); c.go('new', 'whole', 'W', 1, need=35, sim=sim, SAY_S=3)
t0 = time.time(); up = 0; last = None; seen = []; T = 150
while time.time() - t0 < T and not c.saw('in', 'W'):
    t = time.time() - t0
    say({'swing2of3': 60 if t % 3 < 1.2 else 20, 'long': 60 if t % 40 < 20 else 20, 'instant': 60 if t % 12 < 1 else 20}[pat])
    f = (c.d / 'quiet.flag').exists()
    if f != last: seen.append((round(t), 'up' if f else 'down')); last = f
    up += f * .1; time.sleep(.1)
s = [t for t, b, k, n in c.ev() if k != 'whole' and b == 'in' and t > t0]
print(pat, f'sign stood {up:.0f} of {time.time() - t0:.0f} s', seen[:14], 'whole ran', c.saw('in', 'W'), f'longest time without a small start {max([b - a for a, b in zip(s, s[1:])] + [0]):.0f} s'); c.stop()
