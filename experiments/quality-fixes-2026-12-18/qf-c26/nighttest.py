"""Does tonight's script hold to its rules? Run in this lane's turn of the queue; the flag, the lock, the idle time and the row file are
stand-ins of its own. No figure of this is a timing.    python -B nighttest.py"""
import pathlib, sys, time      # noqa: E401
import lane26 as L, night26 as N, time26 as T      # noqa: E401
work = pathlib.Path('G:/strehl-work/qf-c26/nighttest'); work.mkdir(parents=True, exist_ok=True)      # noqa: E702
ticket = L.acquire('nighttest', 27)
real_quiet = L.QUIET
try:
    L.QUIET, L.LOCK, N.ROWS, N.OUT = work / 'flag', work / 'lock', work / 'rows.jsonl', work / 'out'
    N.ROWS.unlink(missing_ok=True); L.QUIET.write_text('stand-in')      # noqa: E702
    idle = {'s': 999, 'wow': 0}
    T.idle_now = lambda: idle['s']
    T.probe = lambda: ('stand-in', idle['s'], idle['wow'])
    cells = lambda **k: N.PARTS.update({x: [] for x in N.PARTS} | k)      # noqa: E731
    sys.argv = ['night26.py', '--word']
    def go(what): code = N.main(); print(what, '-> exit', code, 'lock left', L.LOCK.exists(), 'rows', [(r['tag'], r['stopped'], r['exit'], r['equal'], (r['sha'] or '')[:8], r['peak_private_gb'], r['compiler_gcycles'], r['clock_pct_of_base']) for r in N.rows()], flush=True)      # noqa: E501,E702,E704
    cells(export=[('export', 'Web', 'c24', 1), ('export', 'Web', 'c26', 1), ('export', 'Web', 'c26-plate', 1)]); go('three exports')      # noqa: E702
    cells(settle=N.SETTLE[:2], later=[('later', 'typ', 'c24', 1)]); go('a sampled render, a later render')      # noqa: E702
    t0 = time.time(); T.idle_now = lambda: 999 if time.time() - t0 < 12 else 5      # noqa: E702
    cells(later=[('later', 'typ', 'c26', 1), ('later', 'typ', 'c26', 2)]); go('the owner comes back 12 s into a render')      # noqa: E702
    T.idle_now = lambda: 999; idle['s'] = 100; go('the owner is there at the start')      # noqa: E702
    idle.update(s=999, wow=1); go('a game runs at the start')      # noqa: E702
    idle['wow'] = 0; L.QUIET.unlink()      # noqa: E702
    try: go('no flag')      # noqa: E701
    except SystemExit as e: print('no flag -> refused:', e)      # noqa: E701
finally:
    L.QUIET, L.LOCK = real_quiet, L.LOCKS / 'gpu.lock'
    L.release(ticket)
