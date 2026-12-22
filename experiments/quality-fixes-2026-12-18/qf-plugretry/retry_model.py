"""Stage zero of qf-plugretry: how often a plug call fails, today and with a retry, under the measured misses.

    python -I retry_model.py MISSES.json OUT.json [CALLS_PER_SCHEDULE]

The plug's answer state is a two-state Markov chain on 1 s steps, fitted to session 2B's 2 s log: the
stationary miss rate p and the 2 s continuation q = P(miss at t+2 s | miss at t) are matched (the chain's
2 s transition is the square of the 1 s one). A request sent at time t is missed when the chain is in its
miss state at floor(t). Two variants bracket how requests sent a fraction of a second apart share fate:
'shared' (requests in the same second share the state: optimistic) and 'fresh' (the chain is advanced at
least one step for every request, so each request draws anew: pessimistic). An answered request takes
0.15 s (the log's median); a missed one takes the client's whole 3 s wait. The .local lookup is taken to
return the configured address, so it adds no request and no time (on the Pi it can add time: see L below).

Calls, as the host makes them (power.rs): read = GetDeviceInfo, GetStatus. set (switching) =
GetDeviceInfo, GetStatus, Switch.Set (a lost reply is read back, never replayed), GetStatus. Today any
missed request other than the Set's reply fails the call. With a retry, a call that failed on a missed
request waits and starts again from the identity check; a set that already took effect then ends at its
first GetStatus.

A capture (one run with managed power): set(light on) and read(light) at its start; set(light off),
read(camera), set(camera off) at its end. The lamp's plug at p for the lamp lit (p_lit, also used for the
switch-on, pessimistically) and the camera's at p_cam.
"""
import json
import random
import sys


def chain(p, q):
    # 1 s chain (b: hit->miss, r: miss->miss) whose 2 s transition matches p and q (eigenvalue lam1 = r - b,
    # lam1**2 = q2 - a2 where a2 is the 2 s hit->miss rate)
    a2 = p * (1 - q) / (1 - p)
    lam2 = q - a2
    lam1 = lam2 ** 0.5 if lam2 > 0 else 0.0
    b = p * (1 - lam1)
    r = lam1 + b
    return b, r


class Plug:
    def __init__(self, p, q, rng, fresh):
        self.b, self.r = chain(p, q)
        self.rng = rng
        self.fresh = fresh
        self.miss = rng.random() < p
        self.t = 0.0          # time of the chain's current state (whole seconds)
        self.now = rng.random()  # the call starts at a random phase

    def advance_to(self, t):
        while self.t + 1.0 <= t:
            self.t += 1.0
            self.miss = self.rng.random() < (self.r if self.miss else self.b)

    def request(self):
        if self.fresh:
            self.advance_to(max(self.now, self.t + 1.0))
        else:
            self.advance_to(self.now)
        missed = self.miss
        self.now += 3.0 if missed else 0.15
        return not missed

    def wait(self, s):
        self.now += s


def call(plug, kind, waits, budget):
    """One call; True when it succeeds. `waits` empty: today's code (one try)."""
    start = plug.now
    tries = len(waits) + 1
    switched = False
    for k in range(tries):
        ok = plug.request()  # identity check
        if ok:
            ok = plug.request()  # GetStatus
            if ok and kind == 'set' and not switched:
                plug.request()   # Switch.Set: its reply may be lost; the readback decides
                switched = True  # the relay has the requested state (a lost request is not modelled: pessimism
                # is not needed here, a lost Set is read back as unswitched and the next try sends it again)
                ok = plug.request()  # readback
            if ok:
                return True
        if k == tries - 1:
            return False
        if plug.now + waits[k] - start > budget:
            return False
        plug.wait(waits[k])
    return False


def run(n, p, q, waits, budget, seed, fresh):
    rng = random.Random(seed)
    fails = 0
    for _ in range(n):
        fails += not call(Plug(p, q, rng, fresh), 'set', waits, budget)
    return fails


def capture_fail(per_call):
    # five calls: set(light on), read(light), set(light off), read(camera), set(camera off)
    ok = 1.0
    for f in per_call:
        ok *= 1 - f
    return 1 - ok


def main():
    misses = json.load(open(sys.argv[1]))
    out_path = sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 200000
    lit = misses['lamplog']['lit']
    p_lit = lit['rate']
    q = misses['geometric']['q_continue']
    p_cam = 2 / 39  # session 2B: the camera's plug, read once a minute (MEASURED, qf-rigsessions.md section 10)
    schedules = {
        'today (1 try)': ([], 0.0),
        '2 tries, wait 1': ([1.0], 30.0),
        '3 tries, waits 1 2': ([1.0, 2.0], 30.0),
        '4 tries, waits 1 2 2': ([1.0, 2.0, 2.0], 30.0),
        '5 tries, waits 1 2 2 2': ([1.0, 2.0, 2.0, 2.0], 30.0),
        '5 tries, waits 1 1 1 1': ([1.0] * 4, 30.0),
        '6 tries, waits 1 1 1 1 1': ([1.0] * 5, 30.0),
    }
    if len(sys.argv) > 4:  # only the named schedules
        schedules = {k: v for k, v in schedules.items() if k in sys.argv[4].split(';')}
    res = {'p_lit': p_lit, 'p_cam': p_cam, 'q_2s': q, 'calls_per_cell': n, 'chain_1s_lit': chain(p_lit, q),
           'schedules': {}}
    for name, (waits, budget) in schedules.items():
        row = {}
        for fresh in (False, True):
            tag = 'fresh' if fresh else 'shared'
            f_set_lit = run(n, p_lit, q, waits, budget, 1, fresh) / n
            f_set_cam = run(n, p_cam, q, waits, budget, 2, fresh) / n
            # a read is a set's first two requests: bounded above by the set's failure
            cap = capture_fail([f_set_lit, f_set_lit, f_set_lit, f_set_cam, f_set_cam])
            row[tag] = {'set_lit': f_set_lit, 'set_cam': f_set_cam, 'capture_upper': cap}
        res['schedules'][name] = row
        print(name, json.dumps(row))
    open(out_path, 'w').write(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
