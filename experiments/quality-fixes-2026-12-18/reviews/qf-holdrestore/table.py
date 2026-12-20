"""The state table of the review of qf-holdrestore: every (state file, thermostat) pair under each command, run
through the program's own code with model.py's guarded stand-in.

    python -I table.py <path to heating-hold.py> <path to the lane's test_heating_hold.py> <scratch folder>
"""
import importlib.util
import pathlib
import sys

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('model', pathlib.Path(__file__).with_name('model.py'))
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)          # loads and guards the program (asserts the patched paths)

HEAT, OFF = model.HEAT, model.OFF
WRITES = []
_real_write = model.World.write


def logged_write(self, c):
    WRITES.append(float(c))
    return _real_write(self, c)


model.World.write = logged_write

FILES = {
    'absent': None,
    'valid, lowered (found Heat 18, hold 15)': ((HEAT, 18.0), 15.0),
    'valid, not lowered (found Heat 13)': ((HEAT, 13.0), None),
    'corrupt or empty': 'corrupt',
}
THERMS = {
    'Heat 18': (HEAT, 18.0), 'Heat 13': (HEAT, 13.0), 'Heat 15 (hold target)': (HEAT, 15.0),
    'Heat 19.5 (other)': (HEAT, 19.5), 'Off 18': (OFF, 18.0), 'unreadable': None,
}


def show_file(s):
    if s is None:
        return 'absent'
    if s == 'corrupt':
        return 'corrupt'
    return 'found %s/%s, hold %s' % (s[0][0], s[0][1], s[1])


def show_t(t):
    return '%s %s' % ({1: 'Heat', 0: 'Off'}.get(t[0], t[0]), t[1])


def main():
    import os
    os.fsync = lambda fd: None
    print('| State file | Thermostat | Command | Writes | Exit | Thermostat after | State file after |')
    print('| --- | --- | --- | --- | --- | --- | --- |')
    for fname, f in FILES.items():
        for tname, t in THERMS.items():
            for cmd in ('hold', 'release', 'check'):
                fault = 'read_fails' if t is None else None
                therm = t if t is not None else (HEAT, 15.0)
                k = (therm, f, therm, False)
                del WRITES[:]
                nk, code, _ = model.step(k, ('call', cmd, '', fault))
                w = ', '.join('%.1f' % x for x in WRITES) or 'none'
                after = show_t(nk[0]) if t is not None else 'unchanged'
                print('| %s | %s | %s | %s | %s | %s | %s |' % (fname, tname, cmd, w, code, after,
                                                               show_file(nk[1])))


if __name__ == '__main__':
    main()
