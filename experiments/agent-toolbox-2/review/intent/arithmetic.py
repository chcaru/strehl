"""What two rules of the proposal mean in numbers.   python -B arithmetic.py

1. The stake (section 4): a pass multiplies the score by 1.9, a failure by 0.1; over 3 a patch may be
   offered for the rig, over 20 as a default. Exact chances, no simulation: a patch that is right on a
   share p of animals, animals independent.
2. The walk (section 1, 2): how many screens at full size one change of the whole picture asks for."""
from math import ceil, log

UP, DOWN = log(1.9), log(.1)
print('passes in a row to 3: %d, to 20: %d' % (ceil(log(3) / UP), ceil(log(20) / UP)))
print('passes needed to 20 when there was one failure: %d' % ceil((log(20) - DOWN) / UP))
print('share of right animals below which the score falls on average: %.3f' % (-DOWN / (UP - DOWN)))
print('\nright on   mean log growth   chance to have reached 3 within 10, 20    to have reached 20 within 10, 20, 50')


def reached(p, line, n):
    state, done = {(0, 0): 1.}, 0.
    for _ in range(n):
        new = {}
        for (a, b), q in state.items():
            for s, r in (((a + 1, b), p), ((a, b + 1), 1 - p)):
                if s[0] * UP + s[1] * DOWN >= log(line):
                    done += q * r
                else:
                    new[s] = new.get(s, 0) + q * r
        state = new
    return done


for p in (.5, .7, .8, .9, .95):
    print('%6.0f %%   %+.3f            %5.2f %5.2f                               %5.2f %5.2f %5.2f' % (
        100 * p, p * UP + (1 - p) * DOWN, *(reached(p, 3, n) for n in (10, 20)), *(reached(p, 20, n) for n in (10, 20, 50))))

W, H, CW, CH = 9504, 6336, 1268, 846  # a 60 Mpx frame; the canvas of the mock-up changes.png
print('\ntiles of 64 px: %d; screens at full size on the mock-up: %d x %d = %d' % (
    ceil(W / 64) * ceil(H / 64), ceil(W / CW), ceil(H / CH), ceil(W / CW) * ceil(H / CH)))
