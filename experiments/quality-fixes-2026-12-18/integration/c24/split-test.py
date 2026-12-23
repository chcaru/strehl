"""install24.py's rule of what holds the install, on planted process lists; then one live look (read only)."""
import sys
sys.argv = ['install24.py', 'none']
sys.path.insert(0, r'C:\strehl-scratch\impl\qf-c24')
import install24 as T
inst = r'C:\X\Programs\Strehl'
R = (1, 'Strehl.exe', inst + r'\Strehl.exe', True)
cases = [
    ('receiver alone', [R], set(), ([1], [], [])),
    ('a lane in scratch', [R, (2, 'strehl.exe', r'C:\strehl-scratch\bin\strehl.exe', False)], set(), ([1], [], [2])),
    ('installed desktop, no window yet', [R, (3, 'Strehl.exe', inst + r'\Strehl.exe', False)], set(), ([1], [3], [])),
    ('installed command line', [R, (4, 'strehl-cli.exe', inst + r'\strehl-cli.exe', False)], set(), ([1], [4], [])),
    ('a window, any folder', [R, (5, 'Strehl.exe', r'C:\other\Strehl.exe', False)], {5}, ([1], [5], [])),
    ('roll-back folder is not the install', [R, (6, 'Strehl.exe', inst + r'-backup\Strehl.exe', False)], set(), ([1], [], [6])),
    ('program file not readable', [R, (7, 'Strehl.exe', '', False)], set(), ([1], [7], [])),
    ('two receivers', [R, (8, 'Strehl.exe', inst + r'\Strehl.exe', True)], set(), ([1, 8], [], [])),
]
bad = 0
for name, procs, titled, want in cases:
    got = T.split(procs, titled, inst); bad += got != want
    print('ok  ' if got == want else 'BAD ', name, got)
base = dict(wow=0, holding=[], quiet_flag=False, receivers=1)
for k, v in (('wow', 1), ('holding', [3]), ('quiet_flag', True), ('receivers', 2)):
    r = T.good(dict(base, **{k: v}), [1]); bad += r; print('BAD ' if r else 'ok  ', 'refused with', k, v)
bad += not T.good(base, [1])
print('windows seen', len(T.windows()), '| live', T.state()[0], '| bad', bad)
sys.exit(bool(bad))
