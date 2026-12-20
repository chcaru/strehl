"""Exhaustive model check of heating-hold.py (review of qf-holdrestore, 2026-12-20).

    python -I model.py <path to heating-hold.py> <path to the lane's test_heating_hold.py> <scratch folder>

The program's own code runs against a stand-in thermostat. It is loaded by the lane's test loader, which
replaces `subprocess`, T6_DIR, T6_PY, HELPER, LOG, STATE, LOCK and HERE; this script asserts that before it
runs anything, and replaces the two outside calls with the stand-in. Nothing here can reach the thermostat.

The lock serialises every call, so two processes at once reduce to one call after another; a call killed at
any line is modelled by a Crash (a BaseException the program cannot catch) at that line. From each initial
setting every reachable abstract state is explored breadth first:

    (thermostat mode and target, the state file, the owner's setting, whether the thermostat reads what a
    hold wrote and no person has changed since)

Events: hold, release (with and without a token), check, each with every fault below; a person's change of
the setting; and two events from outside the program (the state file lost; a late write of a killed hold).
"""
import collections
import importlib.util
import json
import pathlib
import sys

sys.dont_write_bytecode = True
PROGRAM, TESTS, SCRATCH = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
SCRATCH.mkdir(parents=True, exist_ok=True)

HEAT, OFF = 1, 0
HOLD = 15.0


class Crash(BaseException):
    pass


def load():
    spec = importlib.util.spec_from_file_location('lane_tests_m', TESTS)
    tm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tm)
    folder = SCRATCH / 'model'
    folder.mkdir(exist_ok=True)
    mod = tm.load(PROGRAM, 'hh_model', folder)
    assert isinstance(mod.subprocess, tm.Guard)
    for name in ('T6_DIR', 'T6_PY', 'HELPER', 'LOG', 'STATE', 'LOCK', 'HERE'):
        assert str(getattr(mod, name)).startswith(str(folder)), name
    for f, a in ((mod.read_thermostat, ()), (mod.write_heat_target, (15,))):
        try:
            f(*a)
        except tm.RealPathCalled:
            pass
        else:
            raise AssertionError('outside call not guarded')
    mod.note = lambda **kw: None          # the log is not part of the state
    return mod


M = load()
REAL_WRITE_STATE, REAL_DROP_STATE = M.write_state, M.drop_state


class World:
    """The thermostat, the owner's setting and a fault plan for one call."""

    def __init__(self, therm, owner, held):
        self.therm, self.owner, self.held = therm, owner, held
        self.fault = None
        self.violations = []
        self.reads = 0

    # the stand-in outside calls
    def read(self):
        f = self.fault
        if f == 'crash_at_read':
            raise Crash()
        if f == 'read_fails':
            return 1, None
        if f == 'read_raises':
            raise TimeoutError('read timed out')
        r = {'selected_mode': self.therm[0], 'target_c': self.therm[1]}
        if f and f.startswith('hand_after_read:'):
            self.hand(HANDS[f.split(':', 1)[1]])
            self.fault = None
        return 0, r

    def write(self, c):
        f = self.fault
        c = float(c)
        if f == 'crash_before_write':
            raise Crash()
        if f == 'write_fails':
            return 4, None
        if not 10.0 <= c <= 23.0:
            return 1, None
        self.audit_write(c)
        self.therm = (HEAT, GRID(c))
        self.held = abs(c - HOLD) < 1e-9 and self.held_candidate
        if f == 'crash_after_write':
            raise Crash()
        if f == 'write_took_no_readback':
            return 4, None
        if f == 'write_raises_after_apply':
            raise TimeoutError('helper timed out after the write took')
        return 0, {'selected_mode': self.therm[0], 'target_c': self.therm[1]}

    def audit_write(self, c):
        s = state_now()
        if self.therm[0] != HEAT:
            self.violations.append('b: write changed the mode from %s' % (self.therm[0],))
        if self.owner[0] != HEAT or self.owner[1] is None or c > self.owner[1] + 1e-9:
            self.violations.append('a: wrote %.1f, owner setting %s' % (c, self.owner))
        if not isinstance(s, tuple):
            self.violations.append('c: write with state file %r' % (s,))
        elif not (abs(c - HOLD) < 1e-9 or (s[0][1] is not None and abs(c - s[0][1]) < 1e-9)):
            self.violations.append('d: wrote %.1f, neither hold nor found %s' % (c, s[0]))

    def hand(self, setting):
        self.therm = setting
        self.owner = setting
        self.held = False


HANDS = {'hold_target': (HEAT, 15.0), 'other': (HEAT, 19.5), 'off': (OFF, 18.0), 'cooler': (HEAT, 13.0)}


def GRID(c):
    """How the thermostat stores a written target; replaced per run (exact, 0.5 C steps, whole F)."""
    return c


def f_grid(c):
    return round((round(c * 9 / 5 + 32) - 32) * 5 / 9, 2)

W = None


def state_now():
    """None, 'corrupt', or ((mode, target), hold_target)."""
    try:
        text = M.STATE.read_text()
    except FileNotFoundError:
        return None
    try:
        s = json.loads(text)
        return ((s['found_mode'], s['found_target_c']), s['hold_target_c'])
    except (ValueError, KeyError, TypeError):
        return 'corrupt'


def set_state(s):
    for p in (M.STATE, M.STATE.with_name(M.STATE.name + '.bad'), M.STATE.with_name(M.STATE.name + '.tmp')):
        if p.exists():
            p.unlink()
    if s == 'corrupt':
        M.STATE.write_text('{"schema": ')
    elif s is not None:
        REAL_WRITE_STATE(s[0], s[1])


def ws(found, target):
    if W.held:
        W.violations.append('e: state records %s while the thermostat reads what a hold wrote' % (found,))
    if W.fault == 'crash_in_write_state':
        tmp = M.STATE.with_name(M.STATE.name + '.tmp')
        tmp.write_text('{"partial')
        raise Crash()
    REAL_WRITE_STATE(found, target)
    if W.fault == 'crash_after_write_state':
        raise Crash()


def ds():
    if W.fault == 'crash_before_drop':
        raise Crash()
    REAL_DROP_STATE()


M.write_state, M.drop_state = ws, ds
M.read_thermostat = lambda: W.read()
M.write_heat_target = lambda c: W.write(c)

FAULTS = [None, 'crash_at_read', 'read_fails', 'read_raises', 'crash_in_write_state', 'crash_after_write_state',
          'crash_before_write', 'write_fails', 'crash_after_write', 'write_took_no_readback',
          'write_raises_after_apply', 'crash_before_drop']
TOCTOU = ['hand_after_read:' + h for h in HANDS]


def call(op, token):
    sys.argv = ['heating-hold.py', op] + ([token] if token is not None else [])
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return M.main()
        except Crash:
            return 'killed'
        except Exception as e:  # noqa: BLE001 - an exception the program lets out is exit 1 in Python
            return 'exit1:' + type(e).__name__


def key(w):
    return (w.therm, state_now(), w.owner, w.held)


def restore(k):
    global W
    therm, st, owner, held = k
    W = World(therm, owner, held)
    set_state(st)


def step(k, ev):
    """Apply one event to abstract state k; returns (new key, exit, violations)."""
    restore(k)
    kind = ev[0]
    if kind == 'hand':
        W.hand(HANDS[ev[1]])
        return key(W), None, []
    if kind == 'lose_state':                     # outside: deleted, or a rename lost at a power cut
        if M.STATE.exists():
            M.STATE.unlink()
        return key(W), None, []
    if kind == 'late_hold_write':                # outside: an uncontained killed hold's helper lands late
        W.therm, W.held = (HEAT, HOLD), True
        return key(W), None, []
    op, token, fault = ev[1], ev[2], ev[3]
    W.fault = fault
    W.held_candidate = (op == 'hold')
    before_held = W.held
    code = call(op, token)
    v = list(W.violations)
    # (f) and the product's view after the call
    if op == 'release' and code == 0:
        if W.therm != W.owner:
            st = state_now()
            v.append('f: release exit 0 left %s, owner %s, held-by-program %s' % (W.therm, W.owner, W.held))
    if op == 'check' and code == 1 and W.held:
        v.append('g: check reads released (1) while the thermostat reads what a hold wrote')
    if (op == 'hold' and code == 0 and W.therm[0] == HEAT and W.owner[0] == HEAT
            and None not in (W.therm[1], W.owner[1]) and W.therm[1] > W.owner[1]):
        v.append('a: hold exit 0 left the target above the owner setting')
    return key(W), code, v


def program_events(faults):
    ev = []
    for op in ('hold', 'release', 'check'):
        for tok in ((None,) if op != 'release' else (None, '', '1/21')):
            for f in faults:
                if op == 'check' and f not in (None, 'crash_at_read', 'read_fails', 'read_raises'):
                    continue
                ev.append(('call', op, tok, f))
    return ev


CALLS = program_events(FAULTS)
CALLS_TOCTOU = program_events(FAULTS + TOCTOU)
HAND_EVENTS = [('hand', h) for h in HANDS]
OUTSIDE_EVENTS = [('lose_state',), ('late_hold_write',)]


def explore(initials, events, label, show=40):
    seen = {}
    queue = collections.deque()
    found = collections.OrderedDict()
    for k in initials:
        seen[k] = []
        queue.append(k)
    while queue:
        k = queue.popleft()
        for ev in events:
            nk, code, v = step(k, ev)
            path = seen[k] + [(ev, code)]
            for x in v:
                kk = (x.split(':')[0], x.split(':', 1)[1].strip()[:70])
                if kk not in found:
                    found[kk] = (x, path)
            if nk not in seen:
                seen[nk] = path
                queue.append(nk)
    print('== %s: %d abstract states reached, %d distinct violations' % (label, len(seen), len(found)))
    stranded = [s for s in seen if s[3] and s[1] is None]
    print("   stranded (thermostat reads a hold's write, no state file): %d" % len(stranded))
    if stranded:
        print('     shortest: %s' % fmt(seen[min(stranded, key=lambda s: len(seen[s]))]))
    by_cls = collections.Counter(c for c, _ in found)
    print('   by invariant: %s' % dict(sorted(by_cls.items())))
    for (cls, _), (x, path) in list(found.items())[:show]:
        print('   VIOLATION %s\n     via %s' % (x, fmt(path)))
    if not found:
        print('   no violation')
    return seen, found


def fmt(path):
    out = []
    for ev, code in path:
        if ev[0] == 'call':
            out.append('%s%s%s->%s' % (ev[1], '' if ev[2] is None else '(tok %r)' % ev[2],
                                       '' if ev[3] is None else '[%s]' % ev[3], code))
        else:
            out.append('/'.join(ev))
    return ' ; '.join(out)


def main():
    global GRID
    import os
    os.fsync = lambda fd: None        # this process only: durability is argued in the review, not modelled
    owners = [(HEAT, 12.0), (HEAT, 15.0), (HEAT, 15.2), (HEAT, 15.5), (HEAT, 18.0), (HEAT, 23.0), (HEAT, 24.0),
              (OFF, 18.0), (HEAT, None)]
    fresh = [(o, None, o, False) for o in owners]
    explore(fresh, CALLS, 'R1 program calls only, every crash and failure, no person')
    explore(fresh, CALLS + HAND_EVENTS, "R2 program calls and a person's changes between calls")
    stale = [((HEAT, 15.0), ((HEAT, 18.0), 15.0), (HEAT, 15.0), False),
             ((HEAT, 13.0), ((HEAT, 18.0), 15.0), (HEAT, 13.0), False),
             ((HEAT, 15.0), 'corrupt', (HEAT, 18.0), True)]
    explore(stale, CALLS + HAND_EVENTS, 'R3 from a record left by an unreleased hold, then a person at 15 or 13')
    explore(fresh, CALLS_TOCTOU, "R4 a person's change between a call's read and its write", show=12)
    explore(fresh, CALLS + OUTSIDE_EVENTS, 'R5 events from outside the program (state file lost; late write)',
            show=12)
    GRID = lambda c: round(c * 2) / 2
    grid_half = [(HEAT, 15.5), (HEAT, 16.0), (HEAT, 22.5)]
    explore([(o, None, o, False) for o in grid_half], CALLS + HAND_EVENTS, 'R6 thermostat stores 0.5 C steps')
    GRID = f_grid
    grid_f = [(HEAT, f_grid(c)) for c in (15.4, 16.0, 16.6, 18.3, 22.8, 23.3)]
    print('   whole-F owners: %s' % [o[1] for o in grid_f])
    explore([(o, None, o, False) for o in grid_f], CALLS + HAND_EVENTS, 'R7 thermostat stores whole F')


if __name__ == '__main__':
    main()
