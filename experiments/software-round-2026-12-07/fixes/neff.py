"""Diffraction MTF ratios for the aperture record's correction (DERIVED).

Circular pupil, incoherent: MTF(x) = 2/pi (acos x - x sqrt(1 - x^2)), x = nu / nu_c,
nu_c = pitch / (lambda N_eff) cycles per px (pitch 3.76 um, lambda 0.55 um).
"""
import math

PITCH, LAM = 3.76, 0.55


def mtf(nu, n):
    x = nu * LAM * n / PITCH
    if x >= 1:
        return 0.0
    return 2 / math.pi * (math.acos(x) - x * math.sqrt(1 - x * x))


def ratio(nu, n8, f_from=8.0, f_to=11.0):
    return mtf(nu, n8 * f_to / f_from) / mtf(nu, n8)


for nu in (0.125, 0.175, 0.225):
    print(f"nu {nu}: f/11/f/8 at N_eff(f/8) 18.7 (record) = {ratio(nu, 18.7):.3f}")
# The N_eff at f/8 for which diffraction alone gives f/11/f/8 = r at 0.175 c/px.
for target in (0.94, 0.90, 0.80):
    lo, hi = 1.0, 40.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if ratio(0.175, mid) > target:
            lo = mid
        else:
            hi = mid
    print(f"f/11/f/8 = {target} at 0.175 c/px by diffraction alone: N_eff(f/8) = {lo:.1f}, "
          f"N_eff(f/5.6) = {lo * 5.6 / 8:.1f}")
# The scarab survey's finest ring (0.20-0.25 c/px): f/11/f/8 measured 1.266/1.337.
print("scarab finest ring measured f/11/f/8 =", round(1.266 / 1.337, 3),
      "; record's diffraction prediction =", round(0.150 / 0.573, 3))
