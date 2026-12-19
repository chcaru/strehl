"""qf-review-pinned, after the fix round: where `lift` (pinned_lift of 11dfed38b, restated) can still do harm.
Raw companion samples above black, full = 16383 - 512, companion pin 0.98 full, the 12-05 gains (R 1.784, G 1,
B 2.573); the sensor clips each colour at the pin. Each case: true white-balanced colour -> off, lift.

    python -I liftcase.py
"""
import numpy as np

FULL = 16383.0 - 512.0
CP = 0.98 * FULL
GAIN = np.array([1.7842, 1.0, 2.5732])


def lift(raw):
    wbmax = (raw * GAIN).max()
    if raw.max() < CP:
        return raw
    return np.where(raw >= 0.9 * CP, np.maximum(raw, wbmax / GAIN), raw)


def lift_unclipped(raw):
    """The review's suggestion: a clipped colour (own sample at 0.9 of the pin or more) rises only to the largest
    white-balanced level among the photosite's colours that are not clipped; never lowered."""
    if raw.max() < CP:
        return raw
    clipped = raw >= 0.9 * CP
    if clipped.all():
        return np.full(3, (raw * GAIN).max()) / GAIN   # nothing unclipped to read a hue from: neutral, as lift
    top = (raw * GAIN)[~clipped].max()
    return np.where(clipped, np.maximum(raw, top / GAIN), raw)


def show(raw):
    wb = raw * GAIN
    return 'log2 R/G %+.2f  B/G %+.2f  G %.2f' % (np.log2(wb[0] / wb[1]), np.log2(wb[2] / wb[1]), wb[1] / CP)


cases = [
    ('red-orange glint, red and green clip (true R/G 3)', [6.0, 2.0, 0.3]),
    ('deep blue glint, blue and green clip (true B/G 2.5)', [0.3, 1.2, 3.0]),
    ('orange glint, red clips, green unclipped at 0.93 of the pin', [4.0, 0.93, 0.2]),
    ('blue glint, blue clips, green unclipped at 0.92 of the pin', [0.2, 0.92, 3.5]),
    ('green-white specular (12-05)', [0.85 * 1.6, 1.6, 0.88 * 1.6]),
    ('green-white specular, green and blue clip (12-05, brightest sites)', [0.85 * 3.0, 3.0, 0.88 * 3.0]),
    ('white specular, all three clip', [3.0, 3.0, 3.0]),
]
# after the lift fix: raw samples given directly (units of the pin), the photosite as read
raw_cases = [
    ('near-white specular: red a true 0.89 of the pin, green and blue clipped', [0.89, 1.0, 1.0]),
    ('near-white specular: red a true 0.80 of the pin, green and blue clipped', [0.80, 1.0, 1.0]),
]
print('case: arm  (white-balanced, G in units of the pin)')
for name, wb_true in cases:
    true = np.array(wb_true) * CP / GAIN
    raw = np.minimum(true, CP)
    print(name)
    for a, v in (('true', true), ('off', raw), ('lift', lift(raw)), ('lift-u', lift_unclipped(raw))):
        print('   %-5s %s' % (a, show(v)))
for name, r in raw_cases:
    raw = np.array(r) * CP
    print(name + ' (raw as read)')
    for a, v in (('off', raw), ('lift', lift(raw)), ('lift-u', lift_unclipped(raw))):
        print('   %-5s %s' % (a, show(v)))
