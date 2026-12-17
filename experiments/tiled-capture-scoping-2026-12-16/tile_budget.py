"""Planning arithmetic for tiled capture with today's lens. DERIVED numbers only.

Usage:
    python tile_budget.py

Every input is a constant below with the record it comes from. Nothing is read or written
except stdout. The output is the table in docs/proposals/2026-12-tiled-capture-scoping.md.
"""

import math

# --- Inputs (source in the comment) -------------------------------------------------------
PITCH_UM = 3.756          # A7CR photosite, 35.7 mm / 9504 px
LAMBDA_UM = 0.535         # green, the engine's nominal wavelength (render logs, "535")
N_SET = 8.0               # f/8, the default since 2026-12-07 (decisions-2026-12-07)
# Green diffraction cutoffs, cycles/px, at f/8:
CUT_1X = 0.632            # weevil at about 1x, night 7 product render P (render log, "G: cutoff 0.632")
CUT_283 = 0.382           # closest focus, optics lane (frontier capture.md, C4 mechanism 1)
# Tile counts touching the weevil at 25 % overlap (subject-extent.txt, this folder)
TILES = {1.0: 1, 1.7: 4, 2.0: 9, 2.83: 14}
MOSAIC_MP = {1.0: 60, 1.7: 184, 2.0: 376, 2.83: 636}
# Whole weevil at 1x. Revised after the review (E12): the tool's own ends, which the owner prefers
# ("i'd rather have the tool find the subject's ends", night 7): Start 24018, End 25021, step 8
# (rig-day8.md, Part 1) = 126 planes; night 7's 24053..25011 gives 121. The first version used the
# owner's older marks 23850..25206 (171 planes), which scale everything below by 1.36.
PLANES_1X = 126
PLANES_1X_OWNER_MARKS = math.ceil((25206 - 23850) / 8) + 1
# One hold gives about 75 minutes of capture: the 90-minute cap counts from hold-on and includes the
# 15-minute settle (review E2; session-hold.md; rig-day8.md, G1 held 13:36, cap 15:06).
HOLD_CAPTURE_MIN = 75
# Share of the whole depth one tile spans: ARGUED range; the close tile of the pronotum
# (153 planes at step 13, results-close-tile.md) sits near the low end.
TILE_DEPTH_SHARE = (0.3, 0.6, 1.0)
# Capture: a four-shot group costs 4 T + 3.1 s (frontier summary item 3, MEASURED);
# a plane also pays the move and settle, fitted to G1 (31 planes, 13:51:23 to 14:06:07,
# 5 s base, 0.5 s and 1/40 s highlight groups every 2 planes; rig-day8.md):
GROUP_OVERHEAD_S = 3.1
G1_S_PER_PLANE = (14 * 3600 + 6 * 60 + 7 - (13 * 3600 + 51 * 60 + 23)) / 31
# Disk: G1 8.11 GB for 63 four-shot groups (rig-day8.md, captures table)
GB_PER_GROUP = 8.11 / 63
GROUPS_PER_PLANE = 1 + 2 * 0.5   # base group, plus highlight and reactive groups every 2
COMPACT = 18.6 / 51               # calibrated compact, round 4 (memory note; capture-storage plan)
# Render: 52-plane product stack, GPU fold, first render 42.8 s, 41-43 GB private
# (frontier-impl README, "The final timing")
RENDER_S_PER_PLANE = 42.8 / 52
# Exposure styles at 1x: the owner's own (1 s base, ladder 1/20 s and 1/200 s every 2) and
# the calibration's suggestion for the weevil (5 s, 0.5 s and 1/40 s every 2), rig-night7.md
STYLES = {"owner 1 s": (1.0, 1 / 20, 1 / 200), "calibration 5 s": (5.0, 0.5, 1 / 40)}
SHUTTERS = [1 / 200, 1 / 160, 1 / 125, 1 / 100, 1 / 80, 1 / 60, 1 / 50, 1 / 40, 1 / 30, 1 / 25,
            1 / 20, 1 / 15, 1 / 13, 1 / 10, 1 / 8, 1 / 6, 1 / 5, 1 / 4, 0.3, 0.4, 0.5, 0.6, 0.8,
            1.0, 1.3, 1.6, 2.0, 2.5, 3.2, 4.0, 5.0, 6.0, 8.0, 10.0, 13.0, 15.0, 20.0, 25.0, 30.0]


def nearest_shutter(t):
    return min(SHUTTERS, key=lambda s: abs(math.log(s / t)))


def working_n(cut):
    """Image-side working f-number from a green cutoff in cycles/px."""
    return 1.0 / (cut / (PITCH_UM / 1000) * (LAMBDA_UM / 1000))


N_1X = working_n(CUT_1X)
N_283 = working_n(CUT_283)
# Pupil ratio p from N_w = N (1 + m / p), fitted to the two cutoffs (m = 1.0 and 2.83)
P_FROM_1X = 1.0 / (N_1X / N_SET - 1)
P_FROM_283 = 2.83 / (N_283 / N_SET - 1)
P_RATIO = (P_FROM_1X + P_FROM_283) / 2


def n_work(m):
    if m == 1.0:
        return N_1X
    if m == 2.83:
        return N_283
    return N_SET * (1 + m / P_RATIO)


def na_obj(m):
    return m / (2 * n_work(m))


def detail_limit_cyc_per_mm(m):
    """Object-side frequency where detail ends: 0.8 of the optics cutoff, or the pixels'
    Nyquist limit if lower. 0.8 of cutoff is where a diffraction-limited MTF is about 0.1."""
    optics = 0.8 * 2 * na_obj(m) / (LAMBDA_UM / 1000)
    nyquist = 0.5 / (PITCH_UM / 1000 / m)
    return min(optics, nyquist), optics, nyquist


def plane_seconds(t, th, tr):
    move = G1_S_PER_PLANE - ((4 * 5.0 + GROUP_OVERHEAD_S)
                             + 0.5 * ((4 * 0.5 + GROUP_OVERHEAD_S) + (4 / 40 + GROUP_OVERHEAD_S)))
    return (4 * t + GROUP_OVERHEAD_S) + 0.5 * ((4 * th + GROUP_OVERHEAD_S) + (4 * tr + GROUP_OVERHEAD_S)) + move


def main():
    print(f"working f-number: 1x {N_1X:.1f}, 2.83x {N_283:.1f}; pupil ratio p from each "
          f"{P_FROM_1X:.2f} / {P_FROM_283:.2f}, used {P_RATIO:.2f}")
    print(f"G1 seconds per plane (MEASURED) {G1_S_PER_PLANE:.2f}; planes of the whole weevil at 1x {PLANES_1X} "
          f"(tool's ends; the owner's older marks give {PLANES_1X_OWNER_MARKS})")
    print(f"disk per plane as captured {GB_PER_GROUP * GROUPS_PER_PLANE:.3f} GB; compacted x{COMPACT:.3f}\n")
    base_detail = detail_limit_cyc_per_mm(1.0)[0]
    for m in (1.0, 1.7, 2.0, 2.83):
        lim, opt, nyq = detail_limit_cyc_per_mm(m)
        planes_factor = (na_obj(m) / na_obj(1.0)) ** 2
        expo = (n_work(m) / N_1X) ** 2
        print(f"m {m:.2f}: tile {35.7 / m:.1f} x {23.8 / m:.1f} mm, {PITCH_UM / m:.2f} um/px, NA {na_obj(m):.3f}, "
              f"detail ends {lim:.0f} cyc/mm (optics {opt:.0f}, pixels {nyq:.0f}) = x{lim / base_detail:.2f}; "
              f"planes x{planes_factor:.2f} per mm of depth; exposure x{expo:.2f}; tiles {TILES[m]}; "
              f"mosaic {MOSAIC_MP[m]} MP, linear master {MOSAIC_MP[m] * 12 / 1000:.1f} GB")
        for name, (t, th, tr) in STYLES.items():
            ts, ths, trs = (nearest_shutter(x * expo) for x in (t, th, tr))
            sp = plane_seconds(ts, ths, trs)
            row = []
            for share in (TILE_DEPTH_SHARE if m > 1.0 else (1.0,)):
                planes = math.ceil(PLANES_1X * planes_factor * share)
                tile_min = planes * sp / 60
                pic_h = tile_min * TILES[m] / 60
                gb = planes * GB_PER_GROUP * GROUPS_PER_PLANE * TILES[m]
                render_min = planes * RENDER_S_PER_PLANE * TILES[m] / 60
                holds = math.ceil(tile_min / HOLD_CAPTURE_MIN)
                row.append(f"share {share}: {planes} planes/tile, {tile_min:.0f} min/tile ({holds} hold(s)), "
                           f"{pic_h:.1f} h/picture, {gb:.0f} GB captured ({gb * COMPACT:.0f} compacted), "
                           f"render {render_min:.0f} min")
            print(f"   {name}: shutters {ts:.3g} / {ths:.3g} / {trs:.3g} s, {sp:.1f} s per plane")
            for r in row:
                print(f"      {r}")
        if m == 2.83:
            # Single-shot variant (ARGUED option): one shot costs T + 1.66 - 1/60 s
            # (results.md Q5: "One shot at 1/60 s 1.66"); a RAW is 8.11 GB / 252 = 32 MB (G1).
            t, th, tr = (nearest_shutter(x * expo) for x in STYLES["owner 1 s"])
            one = 1.66 - 1 / 60
            sp1 = (t + one) + 0.5 * ((th + one) + (tr + one)) + (G1_S_PER_PLANE - (
                (4 * 5.0 + GROUP_OVERHEAD_S) + 0.5 * ((4 * 0.5 + GROUP_OVERHEAD_S) + (4 / 40 + GROUP_OVERHEAD_S))))
            gb1 = 8.11 / 252 * 2
            planes = math.ceil(PLANES_1X * planes_factor * 0.6)
            print(f"   single shot at the same shutters (a quarter of the light, twice the noise): "
                  f"{sp1:.1f} s per plane; share 0.6: {planes} planes/tile, "
                  f"{planes * sp1 / 60:.0f} min/tile, {planes * sp1 / 60 * TILES[m] / 60:.1f} h/picture, "
                  f"{planes * gb1 * TILES[m]:.0f} GB captured")
            # Equal light (review E11): four times each shutter, to the nearest the camera offers.
            t4, th4, tr4 = (nearest_shutter(4 * x) for x in (t, th, tr))
            sp4 = (t4 + one) + 0.5 * ((th4 + one) + (tr4 + one)) + (G1_S_PER_PLANE - (
                (4 * 5.0 + GROUP_OVERHEAD_S) + 0.5 * ((4 * 0.5 + GROUP_OVERHEAD_S) + (4 / 40 + GROUP_OVERHEAD_S))))
            print(f"   single shot at equal light (shutters {t4:.3g} / {th4:.3g} / {tr4:.3g} s): {sp4:.1f} s per plane; "
                  f"share 0.6: {planes * sp4 / 60:.0f} min/tile, {planes * sp4 / 60 * TILES[m] / 60:.1f} h/picture, "
                  f"{planes * gb1 * TILES[m]:.0f} GB captured")


if __name__ == "__main__":
    main()
