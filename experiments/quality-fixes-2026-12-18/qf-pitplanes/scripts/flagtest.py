import sys, os, tempfile, pathlib
t = tempfile.mkdtemp(); os.environ['JOB_LOCKS'] = t; (pathlib.Path(t)/'queue').mkdir()
sys.path.insert(0, 'G:/strehl-work/qf-pitplanes'); sys.argv = ['x']
import job2
print('a made lock folder WITHOUT any flag, no JOB_QUIET_MARK: flag() says', job2.flag()); job2.MARK = 'x'; print('the same with a mark set: flag() says', job2.flag())
