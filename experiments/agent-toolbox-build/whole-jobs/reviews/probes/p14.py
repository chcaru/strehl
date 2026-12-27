from kit import *
# the same call on main: its fill is a small job (`pace.held`), asked inside a wrapper that holds a slot
c = Case('parent-main'); child = '|'.join([sys.executable, '-B', str(G / 'job.py'), 'old', 'pace', 'INNER', '1', str(c.log)])
c.go('old', 'pace', 'wrapper', .1, child=child); print('inner got a slot beside its parent:', c.until(lambda: c.saw('in', 'INNER'), 20)); c.until(lambda: c.saw('end', 'wrapper')); print('left', c.left()); c.stop()
