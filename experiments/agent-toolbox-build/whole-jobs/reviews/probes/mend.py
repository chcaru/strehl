import pathlib
B = pathlib.Path('mend/scripts/bench')
def ch(f, *pairs):
    t = (B / f).read_text('utf-8')
    for a, b in pairs: assert t.count(a) == 1, (f, t.count(a), a); t = t.replace(a, b)
    (B / f).write_text(t, 'utf-8', newline='\n')
ch('render.py',
 ("    ours = lambda file: pace.written_by(file) == (pid, began)\n    if locks() is None:\n        return\n", """    def ours(file):                             # one read: a living job may stand there at the next one
        text = pace._sure(file) or ''
        line = re.search(r'^born (\\d+) (\\d+\\.\\d+)\\n', text, re.M)
        return text if line and (int(line[1]), float(line[2])) == (pid, began) else ''
    if locks() is None:
        return
"""),
 ("        if ours(lock / 'owner.txt'):\n            pace.give_back(lock, pace._sure(lock / 'owner.txt'))\n", "        if text := ours(lock / 'owner.txt'):\n            pace.give_back(lock, text)\n"),
 ("    if ours(locks() / 'quiet.flag'):  ", "    if text := ours(locks() / 'quiet.flag'):  "),
 ("        pace._take_away(locks() / 'quiet.flag', pace._sure(locks() / 'quiet.flag'))\n", "        pace._take_away(locks() / 'quiet.flag', text)\n"),
 ("""    with contextlib.suppress(psutil.Error):
        process = psutil.Process(pid)
        while abs(process.create_time() - born) < 1 and process.is_running():
            children.update({c.pid: c.create_time() for c in process.children(recursive=True)})
            time.sleep(1)
""", """    while not pace.ended(pid, born):            # a question that Windows refuses once is no end
        with contextlib.suppress(psutil.Error):
            children.update({c.pid: c.create_time() for c in psutil.Process(pid).children(recursive=True)})
        time.sleep(1)
"""),
 ("                    stopped = 'stopped: %.1f GB free, the line is %.0f' % (lowest, STOP_GB)\n", "                    stopped = 'stopped: %.1f GB free, the line is %.0f' % (lowest, STOP_GB)\n                elif pace.room()[0] < pace.PROMISE_GB:\n                    stopped = 'stopped: the PC could promise less than %.0f GB more' % pace.PROMISE_GB\n"))
ch('pace.py',
 ("    who = written_by(file)\n    if not who:\n        return False\n    try:   ", "    who = written_by(file)\n    return bool(who) and ended(*who)\n\n\ndef ended(pid, began):\n    \"\"\"Whether this program has ended. False where Windows does not say.\"\"\"\n    who = pid, began\n    try:   "),
 ("NEAR, LOST, STEADY, AGAIN_S = 10, 3, 3, 60\n", "NEAR, LOST, STEADY, AGAIN_S = 10, 3, 3, 60\nROW_S, REST_S, PROMISE_GB = 15 * 60, 5 * 60, 3.       # so long whole jobs may follow one another; so long the small ones go then\n"),
 ("            stands, now, taken = _read(flag), time.time(), list(root.glob('gpu*.lock'))\n", "            stands, now, taken = _read(flag), time.time(), list(root.glob('gpu*.lock'))\n            if any('STARTED THIS ONE' in _own(lock) for lock in taken):\n                raise Inside(f'{what} wants the PC to itself, and the program that started this one holds a lock: it would wait for that for ever. '\n                             'Nothing was started. Take no lock round it')\n"),
 ("    def leave(on=False, pause=0):\n", "    def leave(on=False, pause=0):\n        if on and time.time() - _since(root) > ROW_S:       # a row of them: the small jobs have a turn\n            on, pause = False, REST_S\n"),
 ("                    _raise(flag, sign)\n                    continue\n", "                    _since(root, time.time())\n                    _raise(flag, sign)\n                    continue\n"),
 ("def _next(root, say=print", "def _since(root, now=None):\n    \"\"\"When the first of a row of whole jobs raised the sign.\"\"\"\n    file = root / 'whole' / '.since'\n    with contextlib.suppress(OSError, ValueError):\n        if now:\n            file.write_text(repr(now), 'utf-8')\n        return float(_read(file))\n    return time.time()\n\n\ndef _next(root, say=print"))
ch('__init__.py', ("        if why:                                             # it keeps", "        if not why and _pace.room()[0] < _pace.PROMISE_GB:\n            why = f'this PC could promise less than {_pace.PROMISE_GB:.0f} GB more'\n        if why:                                             # it keeps"))
