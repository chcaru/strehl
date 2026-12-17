"""Reviewer's recalculation of the scoping document's derived chains. Prints only.

Usage:
    python recheck.py

Every input is a constant with its source. Where the review re-chooses an input (the
tool's ends instead of the owner's old marks, the physical cutoff instead of the lane's
low value, a cascade MTF instead of "whichever is first", the hold's real capture
window), it says so beside the constant.
"""

import math

PITCH_UM = 3.756
LAM_UM = 0.535

# --- 1. Detail limit: cascade of diffraction MTF and photosite aperture ------------------
# The lane takes the first of optics (0.8 fc) and pixels (Nyquist). The review takes the
# frequency where the product of diffraction MTF and the photosite's sinc falls to 0.1,
# with the lens's measured share of diffraction at f/8 (0.83 to 0.93, restoration.md)
# applied as a flat factor, and the physical green cutoff read as 0.38 to 0.40 at closest
# focus (restoration.md, "The reading adopted here"). At 1x the engine's 0.632 is used,
# with 0.57 as a 10 % lower case (the engine's fits run high at close focus; at 1x unknown).


def diff_mtf(nu):
    if nu >= 1:
        return 0.0
    return (2 / math.pi) * (math.acos(nu) - nu * math.sqrt(1 - nu * nu))


def sinc(f):
    return 1.0 if f == 0 else math.sin(math.pi * f) / (math.pi * f)


def limit(fc, share=1.0, thr=0.1):
    f = 0.0
    while f < 0.5:
        if share * diff_mtf(f / fc) * sinc(f) < thr:
            return f
        f += 0.0005
    return 0.5


print("1. Detail limit (cycles/px), cascade to 0.1, and the gain in cycles/mm on the subject")
for fc1 in (0.632, 0.57):
    l1 = limit(fc1)
    for fc3 in (0.382, 0.39, 0.40):
        for share in (1.0, 0.93, 0.83):
            l3 = limit(fc3, share)
            gain = (l3 * 2.83) / (l1 * 1.0)
            print(f"   1x fc {fc1}: {l1:.3f} c/px | 2.83x fc {fc3}, lens {share}: {l3:.3f} c/px "
                  f"-> gain {gain:.2f}")
print("   the lane's rule (first of 0.8 fc and 0.5): "
      f"{min(0.8 * 0.382, 0.5) * 2.83 / min(0.8 * 0.632, 0.5):.2f}")

# --- 2. Micrometres per focus unit at closest focus --------------------------------------
# restoration.md: "0.0106 waves of defocus at the f/5.66 pupil edge per focus unit";
# N_eff / N = 2.2 to 2.3 at closest focus (same record). Object-side depth per unit
# dz = 2 W lambda / NA^2, NA = m / (2 N_eff).
print("\n2. Micrometres of subject depth per focus unit at closest focus (DERIVED)")
for r in (2.2, 2.3):
    na = 2.83 / (2 * 5.66 * r)
    dz = 2 * 0.0106 * LAM_UM / na ** 2
    print(f"   N_eff/N {r}: NA {na:.4f}, {dz:.2f} um per unit; f/8 DOF lambda/NA^2 "
          f"{LAM_UM / (2.83 / (2 * 8 * r)) ** 2:.0f} um")
print("   the 2026-11-23 close tile, 62800 to 60830 = 1970 units: about "
      f"{1970 * 0.96 / 1000:.1f} to {1970 * 1.05 / 1000:.1f} mm of depth")

# --- 3. Capture time per plane (the lane's model, checked on night 7's P) ----------------
MOVE = (884 / 31) - ((4 * 5 + 3.1) + 0.5 * ((4 * 0.5 + 3.1) + (4 / 40 + 3.1)))
p_model = (4 * 5 + 3.1) + (4 * 0.5 + 3.1) + (4 / 40 + 3.1) + MOVE  # P: both groups every plane
print(f"\n3. Move and settle per plane from G1: {MOVE:.2f} s. Night 7's P (41 planes, both highlight "
      f"groups every plane): model {p_model:.1f} s a plane, measured {1385 / 41:.1f} s")


def sp(t, th, tr, every=2):
    return (4 * t + 3.1) + (1 / every) * ((4 * th + 3.1) + (4 * tr + 3.1)) + MOVE


styles = {"owner 1 s x2.74 -> 2.5 s": (2.5, 0.125, 0.0125),
          "calibration 5 s x2.74 -> 13 s": (13.0, 1.3, 1 / 15)}
# --- 4. What fits under one hold ---------------------------------------------------------
# session-hold.md: cap 90 min from the FIRST hold-on, never reset by a stack; the settle is
# 15 min inside it. So one hold gives about 75 min of capture, shared by every tile that
# adopts it.
print("\n4. Planes that fit in one hold's 75 minutes of capture")
for name, (t, th, tr) in styles.items():
    s = sp(t, th, tr)
    print(f"   {name}: {s:.1f} s a plane -> {int(75 * 60 / s)} planes a hold; "
          f"tiles of 151 / 301 / 501 planes take {151 * s / 60:.0f} / {301 * s / 60:.0f} / "
          f"{501 * s / 60:.0f} min")

# --- 5. Base planes: the owner's old marks against the tool's ends -----------------------
# rig-night7.md: owner's marks 23850..25206 at step 8 = 171 planes; the owner, the same
# evening: "i'd rather have the tool find the subject's ends"; the tool's plan 121 planes
# (night 7, its own line) and 24018..25021 at step 8 = 126 (day 8).
print("\n5. Planes per tile at 2.83x with the tool's ends instead of the owner's old marks")
for base in (171, 126, 121):
    row = [math.ceil(base * 2.93 * s) for s in (0.3, 0.6, 1.0)]
    print(f"   base {base}: {row}; middle tile {row[1] * sp(2.5, 0.125, 0.0125) / 60:.0f} min at 2.5 s, "
          f"picture {14 * row[1] * sp(2.5, 0.125, 0.0125) / 3600:.1f} h, {14 * row[1] * 0.257 / 1000:.2f} TB")

# --- 6. Step 0 and the pilot: rig time with per-tile overheads ---------------------------
# Managed power on (the owner's setting): camera off at each stack's end, warm-up about 13 min
# at the next Start (rig-day8.md). A hold's settle 15 min whenever a fresh hold is taken.
# Range search 63 s; one calibration about 7 min.
print("\n6. Step 0 and pilot rig time (minutes)")
s1 = sp(2.5, 0.125, 0.0125)
for planes in (151, 301):
    stack = planes * s1 / 60
    holds = math.ceil(stack / 75)
    print(f"   step 0, {planes} planes at 2.5 s: warm-up 13 + settle 15 + calibration 7 + stack {stack:.0f}"
          f" = {13 + 15 + 7 + stack:.0f} min ({(13 + 15 + 7 + stack) / 60:.1f} h); holds needed {holds}")
    s13 = sp(13, 1.3, 1 / 15)
    print(f"   step 0, {planes} planes at the calibration's 13 s: stack {planes * s13 / 60:.0f} min "
          f"({planes * s13 / 3600:.1f} h), holds needed {math.ceil(planes * s13 / 60 / 75)}")
for planes in (151, 301):
    tile = planes * s1 / 60
    per_tile = 13 + 15 + 1 + 5  # warm-up, fresh settle (a hand move ends the kept 75-min window soon), range, move
    total = 3 * (tile + per_tile) + 7 + 12 + 6 + 10  # calibration, A0 40 planes, flat pair 20 planes, card restage
    print(f"   pilot, tiles of {planes} planes: 3 x ({tile:.0f} + {per_tile}) + 35 = {total:.0f} min "
          f"({total / 60:.1f} h); disk {3 * planes * 0.257 + 60 * 0.257:.0f} GB")

# --- 7. Single shot at equal noise ----------------------------------------------------
one = 1.66 - 1 / 60
print("\n7. Single shot, 2.83x: at the same shutter (quarter of the light) "
      f"{(2.5 + one) + 0.5 * ((0.125 + one) + (0.0125 + one)) + MOVE:.1f} s a plane; at four times "
      f"the shutter (equal light) {(10 + one) + 0.5 * ((0.5 + one) + (0.05 + one)) + MOVE:.1f} s, "
      f"against four-shot {s1:.1f} s")

# --- 8. Stage travel for the weevil ---------------------------------------------------
tile = (35.7 / 2.83, 23.8 / 2.83)
print(f"\n8. Weevil grid 4 x 4 at 25 %: travel {3 * 0.75 * tile[0]:.1f} x {3 * 0.75 * tile[1]:.1f} mm "
      f"(the document's 18.3 x 12.2 subtracts a tile from 30.9 x 20.6, which are the mosaic's "
      f"kilopixels, not millimetres: {30888 * PITCH_UM / 2.83 / 1000:.1f} x {20592 * PITCH_UM / 2.83 / 1000:.1f} mm)")

# --- 9. Glint shift: fixed lights against lights carried ---------------------------
print("\n9. Share of the glint shift that carrying the lights removes: (1/L) / (1/D + 1/L)")
for D in (120, 260):
    for L in (100, 150, 250):
        print(f"   D {D} mm, lamp {L} mm: {(1 / L) / (1 / D + 1 / L):.2f}")
