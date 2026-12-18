"""Inventory of capture runs: one row per run, from manifest, journal and result (read-only).

Usage: python inventory.py ROOT [ROOT...] > inventory.tsv
"""
import collections
import datetime
import json
import os
import sys


def shutter_s(v):
    num, den = v >> 16, v & 0xFFFF
    return num / den if den else float("nan")


def row(d):
    try:
        m = json.load(open(os.path.join(d, "manifest.json")))
    except Exception:
        return None
    res = {}
    try:
        res = json.load(open(os.path.join(d, "result.json")))
    except Exception:
        pass
    props = m.get("initial_status", {}).get("properties", {})
    shut = collections.Counter()
    iso = collections.Counter()
    ev = collections.Counter()
    planes = set()
    try:
        for line in open(os.path.join(d, "events.jsonl")):
            try:
                e = json.loads(line)
            except Exception:
                continue
            ev[e["event"]] += 1
            if e["event"] == "exposure_intent":
                shut[round(shutter_s(e["data"]["shutter"]), 5)] += 1
                iso[e["data"]["iso"]] += 1
            if e["event"] in ("capture_complete", "capture_buffered"):
                p = e["data"].get("plane")
                if p is not None:
                    planes.add(p)
    except FileNotFoundError:
        pass
    nraw = sum(1 for f in os.listdir(d) if f.endswith(".straw") or f.upper().endswith(".ARW"))
    fp = m.get("focus_positions", [])
    plan = m.get("plan") or {}
    hl = plan.get("highlight")
    t0 = datetime.datetime.fromtimestamp(m.get("started_unix_ms", 0) / 1000)
    sv = props.get("ShutterSpeed", {}).get("value")
    return [
        os.path.basename(d),
        t0.strftime("%Y-%m-%d %H:%M"),
        m.get("capture_kind"),
        res.get("outcome", "-"),
        str(m.get("pixel_shift_shots")),
        str(nraw),
        str(len(planes)),
        str(len(fp)),
        f"{fp[0]}..{fp[-1]}" if fp else "-",
        str(plan.get("step", "-")),
        str(props.get("FNumber", {}).get("value")),
        str(dict(iso)),
        f"{shutter_s(sv):.4g}" if sv else "-",
        ";".join(f"{k:g}x{v}" for k, v in sorted(shut.items())),
        "hl" if hl else "-",
        str(m.get("raw_format")),
        str(props.get("RAW_FileCompressionType", {}).get("value")),
        str(props.get("LensName", {}).get("value")),
    ]


hdr = ["run", "start", "kind", "outcome", "ps", "raws", "planes", "plan_pos", "range", "step", "F",
       "iso", "body_shutter", "exposures", "hl", "raw_format", "cmp", "lens"]
print("\t".join(hdr))
for root in sys.argv[1:]:
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        if os.path.isdir(d):
            r = row(d)
            if r:
                print("\t".join(str(x) for x in r))
