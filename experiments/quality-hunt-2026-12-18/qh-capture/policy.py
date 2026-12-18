"""Exposure and hold policy model for the close-up (qh-capture, leads 1 and 2).

Every input is a measured figure from the records (cited) or a stated assumption (marked ASSUMED).
Prints one table per scenario: stack minutes, share of planes shot held, photons per frame at the
body's lower quartile, light per unit depth against today's, and relative signal-to-noise power per
unit depth in two bands under two furnace scenarios.

Sources:
- Plan: rig-day10.md A6a and C3 (Accept's close-up plan: 56,169 to 62,109, step 17, 8 s, ladder every
  2 planes at 1.3 s with a reactive 1/8 s; 351 planes, 2,812 RAWs, 251 min). MEASURED.
- Body level: cal-A5.json survey.body (fractions of full scale 14,848 DN at 1.26 s effective). MEASURED.
- Gain 0.400 DN/e at ISO 100, read noise 3.3 e- (ISO 100) and 1.4 e- (ISO 400): frontier capture.md
  table. MEASURED.
- Group cadence 4 T + 3.1 s, floor 4.6 s: frontier capture.md table; night 9 C7 (a). MEASURED.
- Hold: 90 min cap from hold-on, 900 s settle (rig-day10.md Part 2; night 9 H3). MEASURED.
- Furnace: kept mid-band (B2) 0.90 to 0.935 at life size, 1 to 3.2 s (capture.md C8). MEASURED at 1x.
  Close-up scaling by magnification: ARGUED from the 2026-11-23 stillness test (sway 0.18 px rms at
  life size against 0.46 to 0.62 px at closest focus), Gaussian blur model.
"""
import math

FULL_E = 14848 / 0.400            # electrons at full scale, ISO 100
T_SURVEY = 1.2599
BODY = {  # fraction of full scale at T_SURVEY, survey of 2026-12-17 (cal-A5.json)
    "g": {"p25": 0.011786, "p50": 0.026131, "p99": 0.086880},
    "b": {"p25": 0.004580, "p50": 0.010439, "p99": 0.032597},
    "r": {"p25": 0.004714, "p50": 0.008621, "p99": 0.036705},
}
RATE = {c: {k: v * FULL_E / T_SURVEY for k, v in d.items()} for c, d in BODY.items()}
READ = {100: 3.3, 400: 1.4}
DEPTH_UNITS = 62109 - 56169
HOLD_CAP_S = 90 * 60
SETTLE_S = 900
BREAK_S = 20 * 60      # ASSUMED: furnace run to recover the 1 C the house loses in a 90 min hold
MOVE_S = 1.4           # DERIVED: (251 min - groups) / planes on Accept's plan, focus moves and journal


def group_s(t):
    return max(4 * t + 3.1, 4.6)


def plane_s(t, rung=1.3, react=0.125, every=2, light=1.0):
    """Mean time a plane: the base group, plus the ladder's groups every `every` planes. More light
    shortens the base and the rungs alike."""
    base = group_s(t)
    ladder = (group_s(rung / light) + group_s(react / light)) / every
    return base + ladder + MOVE_S


def plan(t, step, light=1.0, iso=100, chunks=False):
    planes = math.floor(DEPTH_UNITS / step) + 1
    ps = plane_s(t, light=light)
    shoot = planes * ps
    first = HOLD_CAP_S - SETTLE_S
    if not chunks:
        held = min(planes, math.floor(first / ps))
        total = SETTLE_S + shoot
    else:
        held = planes
        n_holds = 1 + max(0, math.ceil((shoot - first) / first))
        total = SETTLE_S + shoot + (n_holds - 1) * (BREAK_S + SETTLE_S)
    photons = {c: RATE[c]["p25"] * t * light for c in RATE}
    snr = {c: photons[c] / math.sqrt(photons[c] + READ[iso] ** 2) for c in photons}
    return dict(planes=planes, plane_s=ps, minutes=total / 60, held=held / planes,
                light_per_depth=(t * light / step) / (8.0 / 17), snr=snr, photons=photons)


def kept(sigma_px, f):
    """Signal power a Gaussian blur of sigma_px keeps at f cycles/px."""
    return math.exp(-((2 * math.pi * f * sigma_px) ** 2))


def furnace_scenarios():
    # Life size: B2 (about 0.18 cycles/px) kept 0.90 -> sigma.
    f2, f3 = 0.18, 0.30
    s1 = math.sqrt(-math.log(0.90)) / (2 * math.pi * f2)
    out = {}
    for name, scale in (("as at life size (x1)", 1.0), ("scaled to 2.83x (ARGUED)", 2.83)):
        s = s1 * scale
        out[name] = (s, kept(s, f2), kept(s, f3))
    return out


def main():
    print("Body rates at the close-up, e-/s per photosite (survey 2026-12-17, MEASURED):")
    for c in ("r", "g", "b"):
        print(f"  {c}: " + ", ".join(f"{k} {v:7.1f}" for k, v in RATE[c].items()))
    rows = [
        ("P0 today: ISO 100, 8 s, step 17", dict(t=8.0, step=17)),
        ("P1 ISO 100, 2 s, step 17", dict(t=2.0, step=17)),
        ("P2 ISO 400, 2 s, step 17", dict(t=2.0, step=17, iso=400)),
        ("P3 ISO 100, 8 s, step 17, held chunks", dict(t=8.0, step=17, chunks=True)),
        ("P4 4x light, ISO 100, 2 s, step 17", dict(t=2.0, step=17, light=4.0)),
        ("P5 2x light, ISO 100, 4 s, step 17, chunks", dict(t=4.0, step=17, light=2.0, chunks=True)),
        ("P6 ISO 100, 8 s, step 25, held chunks", dict(t=8.0, step=25, chunks=True)),
        ("P7 8x light, ISO 100, 1 s, step 17", dict(t=1.0, step=17, light=8.0)),
    ]
    fs = furnace_scenarios()
    print()
    print("Furnace blur scenarios (sigma px; kept signal power at B2 0.18 and B3 0.30 cycles/px):")
    for k, (s, k2, k3) in fs.items():
        print(f"  {k}: sigma {s:.2f} px, B2 {k2:.2f}, B3 {k3:.2f}")
    print()
    hdr = ("policy | planes | s/plane | minutes | held | light/depth | SNR/frame g p25, b p25 | "
           "B2 SNR power/depth (x1, 2.83x) | B3 (x1, 2.83x)")
    print(hdr)
    for name, kw in rows:
        p = plan(**kw)
        vals = []
        for band in (1, 2):
            pair = []
            for k, (s, k2, k3) in fs.items():
                kb = k2 if band == 1 else k3
                # SNR power per unit depth: light per depth x (held share x 1 + unheld share x kept)
                pair.append(p["light_per_depth"] * (p["held"] + (1 - p["held"]) * kb))
            vals.append(pair)
        print(f"{name} | {p['planes']} | {p['plane_s']:.1f} | {p['minutes']:.0f} | {p['held']:.2f} | "
              f"{p['light_per_depth']:.2f} | {p['snr']['g']:.0f}, {p['snr']['b']:.0f} | "
              f"{vals[0][0]:.2f}, {vals[0][1]:.2f} | {vals[1][0]:.2f}, {vals[1][1]:.2f}")
    print()
    print("Read noise against photon noise at the body's lower quartile, blue, 2 s:")
    for iso in (100, 400):
        e = RATE["b"]["p25"] * 2.0
        print(f"  ISO {iso}: {e:.0f} e-, SNR {e / math.sqrt(e + READ[iso] ** 2):.2f}")
    print("Tone where ISO 400 gains 10 % SNR over ISO 100 at equal exposure time (DERIVED):")
    # solve e/sqrt(e+1.4^2) = 1.1 e/sqrt(e+3.3^2)
    lo, hi = 0.01, 1000.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        r = math.sqrt(mid + 3.3 ** 2) / math.sqrt(mid + 1.4 ** 2)
        lo, hi = (mid, hi) if r > 1.1 else (lo, mid)
    print(f"  {mid:.0f} electrons a frame")


if __name__ == "__main__":
    main()
