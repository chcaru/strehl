"""qf-closeupplan: planes, minutes, bytes and the host's free-space demand for a close-up plan (arithmetic only).

Inputs are constants measured on night 11's close-up (64 planes, 8 s base, rungs 1.3 s and 1/8 s on every
second plane; its events.jsonl and file sizes). The free-space rule is crates/strehl-capture/src/capacity.rs.

    python -I budget.py > tables/budget.txt
"""
import math

# Seconds a plane, night 11 (focus_intent to focus_intent).
BASE_S, BOTH_S = 35.2, 48.8
GROUP_13, GROUP_18 = 8.16, 4.29          # capture seconds of the two rung groups
ONE_S = BASE_S + (BOTH_S - BASE_S) * GROUP_13 / (GROUP_13 + GROUP_18)   # the 1.3 s rung alone (DERIVED)
# Mean stored bytes of one RAW, MB (decimal).
B, R13, R18, LARGEST = 46.15, 35.28, 26.43, 46.88
# capacity.rs: 1.15 x the largest recent RAW, 160 MiB for RAWs in flight, 64 KiB a file, 512 MiB headroom.
MIB = 2 ** 20
LIMIT, FILE, HEAD = 160 * MIB, 64 * 1024, 512 * MIB
# Overheads, minutes: Start to the first exposure (session 1: 12:43:00 to 13:11:25), of it held 15.
BEFORE, SETTLE = 28.4, 15.0
RETAKE_S = 40.0                          # one 8 s base group taken again, with its two moves (DERIVED)


def planes(span, step):
    """Plan::positions(): every step below the end, then the end itself."""
    return math.ceil(span / step) + 1


def plan(name, span, step, rungs, every, retakes, base=BASE_S, both=BOTH_S):
    n = planes(span, step)
    k = (n + every - 1) // every if rungs else 0
    rung_s = {0: 0.0, 1: ONE_S - BASE_S, 2: both - base}[rungs]
    minutes = (n * base + k * rung_s + retakes * RETAKE_S) / 60
    rung_mb = {0: 0, 1: 4 * R13, 2: 4 * (R13 + R18)}[rungs]
    gb = ((n + retakes) * 4 * B + k * rung_mb) / 1000
    raws = 4 * n + 4 * rungs * k
    need = (4 * (LIMIT + FILE) + (raws - 4) * (1.15 * LARGEST * 1e6 + FILE) + HEAD) / 1e9
    print(f'{name:46s} {n:4d} {raws + 4 * retakes:5d} {minutes:6.0f} {minutes + SETTLE:6.0f} '
          f'{minutes + BEFORE:6.0f} {gb:6.1f} {need:6.1f}')


print(f'{"plan":46s} {"n":>4s} {"RAWs":>5s} {"shoot":>6s} {"held":>6s} {"start":>6s} {"GB":>6s} {"need":>6s}')
print('shoot, held (with the 900 s settle) and start (from Start) in minutes; need = free GB Start asks for')
narrow, wide, hunt = 62137 - 56152, 62386 - 56086, 62100 - 54082
plan('LOW    56,152-62,137, both rungs, 0 retakes', narrow, 34, 2, 1, 0)
plan('LIKELY 56,086-62,386, both rungs, 6 retakes', wide, 34, 2, 1, 6)
plan('HIGH   54,082-62,100, both rungs, 24 retakes', hunt, 34, 2, 1, 24)
plan('likely span, both rungs every 2nd, 6 retakes', wide, 34, 2, 2, 6)
plan('likely span, 1.3 s rung every plane, 6 ret.', wide, 34, 1, 1, 6)
plan('likely span, no rungs, 6 retakes', wide, 34, 0, 1, 6)
plan('half of the likely span, both rungs, 3 ret.', wide / 2, 34, 2, 1, 3)
plan('narrow span, step 17, both rungs every 2nd', narrow, 17, 2, 2, 6)
# Twice the light: every exposure halves (base 8 to 4 s; 4T + 3.1 s; the 1.3 s group loses 2.6 s, 1/8 s 0.25 s).
plan('likely span, both rungs, twice the light', wide, 34, 2, 1, 6, BASE_S - 16, BOTH_S - 16 - 2.85)
print()
for cap in (90, 120, 200):
    shot = int((cap - SETTLE) * 60 // BOTH_S)
    print(f'cap {cap} min: about {shot} planes with both rungs before the release')
print('direct pairs of the alignment at spans 1..32 (6n - 63):',
      {n: 6 * n - 63 for n in (64, 135, 178, 187, 237)}, '(64 and 135: as logged, 321 and 747)')
