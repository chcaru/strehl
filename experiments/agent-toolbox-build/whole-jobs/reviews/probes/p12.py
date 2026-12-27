from kit import *
import psutil
# what a program of the bench that waits for nobody does beside a whole job: does anything stop it? (one that starts the engine by `_run`, as fold, lost, peek)
# and a builder's slot: does the whole job look at build*.lock?
c = Case('build'); [(c.d / b).mkdir() for b in ('build.lock', 'build2.lock')]; [(c.d / b / 'owner.txt').write_text('a lane builds pid 1\n') for b in ('build.lock', 'build2.lock')]
c.go('new', 'whole', 'W', 1); print('a whole job started beside two held build slots:', c.until(lambda: c.saw('in', 'W'), 30)); c.until(lambda: c.saw('end', 'W')); c.stop()
