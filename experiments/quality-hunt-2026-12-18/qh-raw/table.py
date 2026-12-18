"""Collect the per-stack summaries into one Markdown table and a TSV.
Usage: python table.py OUTROOT NAME=label ... > per-stack.md
"""
import json
import os
import sys

root = sys.argv[1]
labels = dict(a.split("=", 1) for a in sys.argv[2:])
rows = []
for name, label in labels.items():
    p = os.path.join(root, name, "summary.json")
    if not os.path.exists(p):
        continue
    S = json.load(open(p))
    ex = S["exposure"]
    g = lambda k: (ex["G1"][k] + ex["G2"][k]) / 2
    d = S["depth"]
    cf = S["colour_focus"]
    step = S.get("step_units_median") or 0

    def off(c):
        x = cf.get(c)
        return f"{x['off_med']:+.2f} ({x['off_med'] * step:+.0f} u, n {x['n']})" if x else "-"

    def kept(c):
        x = cf.get(c)
        return f"{x['amp_kept_at_green_peak_med']:.3f} / {x['amp_kept_p10']:.3f}" if x else "-"

    nul = cf.get("null_G1_minus_G2")
    rb = S.get("rung_banding", {})
    band = "; ".join(f"{k} s: {v['rms_pct_med']:.2f} % (noise {v['noise_pct_med']:.2f})" for k, v in rb.items())
    gm = S.get("ground_mean_dn", {})
    shortest = min(gm, key=lambda k: float(k.split("@")[1])) if gm else None
    rows.append([
        label, f"{S['planes']}", f"{S['base_shutter_s']:g}", f"{step:.0f}", f"{S['minutes']:.0f}",
        f"{g('p50_med'):.0f}", f"{g('p99_max'):.0f}", f"{g('stops_free_p99_max'):.2f}",
        f"{ex['R_over_G_stops']:+.2f} / {ex['B_over_G_stops']:+.2f}",
        f"{g('tile_p10_e'):.0f} / {ex['B']['tile_p10_e']:.0f}",
        f"{100 * g('clip_subj_max'):.3f}",
        f"{S['plane_level_resid_rms_pct']:.2f}",
        (f"{max(S['member_level_vs_m1_pct']['rms']):.2f}" if S.get('member_level_vs_m1_pct') else "-"),
        f"{d['fwhm_planes_med']}", f"{100 * (d['peak_at_first2'] or 0):.1f} / {100 * (d['peak_at_last2'] or 0):.1f}",
        off("R"), off("B"), f"{nul['med']:+.2f}" if nul else "-", kept("R"), kept("B"),
        "; ".join(f"{k} s: {v['base_pinned64']}/{v['groups']}" for k, v in S.get("rungs", {}).items()) or "-",
        (f"{shortest}: {gm[shortest]['first_fifth'][1]:.2f} -> {gm[shortest]['last_fifth'][1]:.2f}" if shortest else "-"),
    ])
hdr = ["stack", "planes", "base s", "step u", "min", "G p50 DN", "G p99 max DN", "stops free at p99 max",
       "R/G, B/G stops", "e- at tile p10 G / B", "G clip % max", "plane level rms %", "members vs m1 rms % (max of 3)", "G FWHM planes",
       "peak at first 2 / last 2 %", "R peak - G (planes)", "B peak - G", "null G1-G2", "R amp kept med / p10",
       "B amp kept", "rung planes with base pinned / rung groups", "ground G1 shortest tier first -> last fifth DN"]
print("| " + " | ".join(hdr) + " |")
print("|" + "---|" * len(hdr))
for r in rows:
    print("| " + " | ".join(r) + " |")
