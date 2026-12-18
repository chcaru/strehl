"""Where the close-up's detail ends, and how far more light moves that end (qh-capture, leads 1 and 6).

Measured anchors (tiled-step0-2026-12-17/README.md, night 9's close-up at f/8, 2.5 s, ISO 100):
- the restoration's green cutoff 0.44 to 0.452 cycles/px (MEASURED by the engine's fit);
- detail above noise ends at about 0.7 of that cutoff (MEASURED by that lane, half-stack signal against
  noise).
Model (DERIVED): incoherent diffraction-limited MTF of a circular pupil; the signal-to-noise power of a
band is MTF(f)^2 * P_subject(f) * photons / photons_ref; detail ends where it falls to the level it had
at 0.7 of the cutoff with the reference light. Two subject spectra are shown: flat (an upper bound on the
gain) and power falling as f^-2 (natural textures; a lower bound). Aberrations and the restoration are
ignored, so the figures are the shape of the gain, not a prediction of a render.
"""
import math

PITCH_UM = 3.76
LAMBDA_UM = 0.55
FC = 0.452          # cycles/px, measured green cutoff at f/8, 2.83x
END0 = 0.70         # detail end as a share of the cutoff, measured


def mtf(nu):
    if nu >= 1:
        return 0.0
    return (2 / math.pi) * (math.acos(nu) - nu * math.sqrt(1 - nu * nu))


def end_for(light, alpha):
    target = mtf(END0) ** 2 * END0 ** (-alpha) / light
    lo, hi = 0.05, 0.9999
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        v = mtf(mid) ** 2 * mid ** (-alpha)
        lo, hi = (mid, hi) if v > target else (lo, mid)
    return 0.5 * (lo + hi)


def main():
    n_w = 1 / (LAMBDA_UM * 1e-3 * FC / (PITCH_UM * 1e-3))
    print(f"working f-number implied by the measured cutoff: N_w = {n_w:.1f}")
    print(f"Airy diameter 2.44 lambda N_w = {2.44 * LAMBDA_UM * n_w:.1f} um = {2.44 * LAMBDA_UM * n_w / PITCH_UM:.1f} px")
    print(f"cutoff / photosite Nyquist (0.5 cycles/px) = {FC / 0.5:.2f}; / red-blue Bayer Nyquist (0.25) = {FC / 0.25:.2f}")
    print(f"object-side NA = m / (2 N_w) at m = 2.83: {2.83 / (2 * n_w):.3f}")
    print()
    print("light x | detail end (share of cutoff), flat spectrum | f^-2 spectrum | in cycles/px (flat, f^-2) | gain in frequency")
    for light in (0.25, 0.5, 1, 2, 4, 8, 16):
        e0 = end_for(light, 0.0)
        e2 = end_for(light, 2.0)
        print(f"{light:6.2f} | {e0:.3f} | {e2:.3f} | {e0 * FC:.3f}, {e2 * FC:.3f} | {e0 / END0:.2f}, {e2 / END0:.2f}")


if __name__ == "__main__":
    main()
