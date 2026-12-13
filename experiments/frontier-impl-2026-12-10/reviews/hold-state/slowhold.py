"""A hold program for the review: honours tokens like a "restore what it found" thermostat script,
and its `check` takes a set time (<state>.check-s) before it reads the state.
usage: slowhold.py <hold|release|check> <state> [token]"""
import sys, time

mode, state = sys.argv[1], sys.argv[2]


def log(line):
    with open(state + '.log', 'a') as f:
        f.write(f'{int(time.time() * 1000)} {line}\n')


def current():
    try:
        return open(state).read().strip()
    except FileNotFoundError:
        return 'running'


import os
if os.path.exists(state + '.' + mode + '-fail'):  # review of bb1378353: a failing hold or release
    log(f'{mode} fails')
    sys.exit(1)
if mode == 'hold':
    found = current()
    if os.path.exists(state + '.hold-noop'):  # exits 0 but the appliance does not switch
        log(f'hold noop was={found}')
        print(f'was={found}', flush=True)
        sys.exit(0)
    open(state, 'w').write('held')
    log(f'hold was={found}')
    print(f'was={found}', flush=True)
elif mode == 'release':
    token = sys.argv[-1]
    if os.path.exists(state + '.release-noop'):  # a broken release: exits 0, switches nothing
        log('release did nothing')
        sys.exit(0)
    if token.startswith('was='):
        open(state, 'w').write(token[4:])
        log(f'release token={token}')
    else:
        log('release with no token: nothing put back')
elif mode == 'check':
    if os.path.exists(state + '.check-once'):  # silent for this one check only (killed at its limit)
        os.remove(state + '.check-once')
        log('check silent once')
        time.sleep(600)
    try:
        time.sleep(float(open(state + '.check-s').read()))
    except FileNotFoundError:
        pass
    s = current()
    log(f'check reads {s}')
    sys.exit(0 if s == 'held' else 1)
