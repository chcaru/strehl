"""Per-frame scan of one capture run (lane qh-raw). Read-only on the capture.

For each chosen frame: restore its exact ARW to scratch, read the CFA with the direct TIFF reader
(checked bit-exact against rawpy in rawio_check), compute per-colour statistics over the active area
only, then delete the restored file.

Per frame (CSV): level percentiles on the subject mask by colour (DN above black and share of the usable
range), clipped shares, the ground's median and mean by colour (the ground mask is the reference frame's
darkest area), the share of subject samples under the read-noise boundary RN^2/g, whole-frame means.
Per frame (NPZ): per 64x64 sub-plane tile and colour, the Laplacian energy minus its noise bias under the
profile's model, and the tile mean; per row (sub-plane rows) the green mean over a fixed lit mask and over
the ground mask.

Usage: python stackscan.py RUN OUTDIR [--hl] [--members-every N] [--plane-every K] [--max-planes M]
"""
import argparse
import csv
import json
import os
import time

import numpy as np

import rawio

G_DN_PER_E = 0.4040        # ILCE-7CR profile, ISO 100 (strehl-core/src/profile.rs)
RN_DN = 1.334              # ISO 100 dark sigma, DN (same source)
WHITE = 15360              # usable white (decoder camera white); container max 16383
TILE = 64                  # sub-plane px (128 sensor px)
BIN = 16                   # mask bin, sub-plane px
CH = ("R", "G1", "G2", "B")
OFF = ((0, 0), (0, 1), (1, 0), (1, 1))


def planes_of(path):
    a, info = rawio.read_tiff(path)
    act, _ = rawio.active(a, info)
    blk = info["black"] or [512] * 4
    out = []
    raw = []
    for i, (dy, dx) in enumerate(OFF):
        p = act[dy::2, dx::2]
        raw.append(p)
        out.append(p.astype(np.float32) - float(blk[i]))
    return out, raw, info


def binmean(x, b):
    h, w = x.shape[0] // b * b, x.shape[1] // b * b
    return x[:h, :w].reshape(h // b, b, w // b, b).mean(axis=(1, 3))


def lap_energy(s, iso_gain):
    # 4-neighbour Laplacian on the colour's own lattice; noise bias = 20 * var (sum of squared taps)
    lap = np.zeros_like(s)
    lap[1:-1, 1:-1] = (s[:-2, 1:-1] + s[2:, 1:-1] + s[1:-1, :-2] + s[1:-1, 2:] - 4 * s[1:-1, 1:-1])
    var = iso_gain * np.clip(s, 0, None) + RN_DN ** 2
    e = lap * lap - 20.0 * var
    e[0, :] = e[-1, :] = 0
    e[:, 0] = e[:, -1] = 0
    return binsum(e, TILE)


def binsum(x, b):
    h, w = x.shape[0] // b * b, x.shape[1] // b * b
    return x[:h, :w].reshape(h // b, b, w // b, b).sum(axis=(1, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--hl", action="store_true", help="also member 1 of each highlight group")
    ap.add_argument("--members-every", type=int, default=0, help="all members of the base group every N planes")
    ap.add_argument("--plane-every", type=int, default=1)
    ap.add_argument("--max-planes", type=int, default=100000)
    ap.add_argument("--ref-planes", default="", help="comma list of planes for the masks (default: 3 spread)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(rawio.TMP, os.path.basename(a.run.rstrip("/\\")))
    fi = rawio.frame_index(a.run)
    _m = json.load(open(os.path.join(a.run, "manifest.json")))
    _sv = _m.get("initial_status", {}).get("properties", {}).get("ShutterSpeed", {}).get("value")
    for _d in fi.values():  # older runs record no exposure per group: the body's shutter at the start
        if _d["shutter_s"] is None and _sv:
            _d["shutter_s"] = (_sv >> 16) / (_sv & 0xFFFF)
    # last complete group per (plane, tier, shutter): the engine uses each plane's last group
    groups = {}
    for name, d in fi.items():
        groups.setdefault((d["plane"], d["tier"], d["shutter_s"], d["group"]), []).append((d["member"], name, d))
    last = {}
    for (pl, tier, sh, g), mem in groups.items():
        if len(mem) < 1:
            continue
        key = (pl, tier, sh)
        t = min(m[2]["t_ms"] for m in mem)
        if key not in last or t > last[key][0]:
            last[key] = (t, sorted(mem))
    base_planes = sorted(pl for (pl, tier, sh) in last if tier == "base")
    base_planes = base_planes[:: a.plane_every][: a.max_planes]
    meta = json.load(open(os.path.join(a.run, "manifest.json")))
    iso = meta.get("initial_status", {}).get("properties", {}).get("IsoSensitivity", {}).get("value", 100)
    gain = G_DN_PER_E * max(iso, 100) / 100.0

    def frame_path(name):
        return os.path.join(a.run, name + ".straw")

    # masks from reference planes (base, member 1)
    if a.ref_planes:
        refp = [int(x) for x in a.ref_planes.split(",")]
    else:
        n = len(base_planes)
        refp = [base_planes[0], base_planes[n // 2], base_planes[-1]]
    gmax = None
    for pl in refp:
        mem = [m for m in last[(pl, "base", [k for k in last if k[0] == pl and k[1] == "base"][0][2])][1]]
        name = mem[0][1]
        p = rawio.restore(frame_path(name), tmp)
        s, _, _ = planes_of(p)
        os.remove(p)
        gb = binmean((s[1] + s[2]) / 2, BIN)
        gmax = gb if gmax is None else np.maximum(gmax, gb)
    top = np.percentile(gmax, 99.5)
    subject_b = gmax > 0.05 * top
    ground_b = gmax < 0.01 * top
    lit_b = (gmax > 0.15 * WHITE) & (gmax < 0.5 * WHITE)
    np.savez_compressed(os.path.join(a.out, "masks.npz"), gmax=gmax, subject=subject_b, ground=ground_b,
                        lit=lit_b, top=top, refp=refp)
    print(f"masks from planes {refp}: top {top:.0f} DN; subject {subject_b.mean():.3f}, ground "
          f"{ground_b.mean():.3f}, lit {lit_b.mean():.3f} of bins", flush=True)

    def up(mb, shape):
        m = np.repeat(np.repeat(mb, BIN, 0), BIN, 1)
        out = np.zeros(shape, bool)
        out[: m.shape[0], : m.shape[1]] = m[: shape[0], : shape[1]]
        return out

    jobs = []
    for i, pl in enumerate(base_planes):
        for (p2, tier, sh), (t, mem) in last.items():
            if p2 != pl:
                continue
            if tier == "base":
                want = [m for m in mem if m[0] == 1]
                if a.members_every and i % a.members_every == 0:
                    want = mem
            elif a.hl:
                want = [m for m in mem if m[0] == 1]
            else:
                want = []
            jobs += [(pl, tier, sh, m) for m in want]
    jobs.sort(key=lambda j: j[3][1])
    print(f"{len(jobs)} frames from {len(base_planes)} planes", flush=True)

    rows = []
    tiles_e, tiles_l, rowg, rowground, keys = [], [], [], [], []
    masks = None
    t0 = time.time()
    for k, (pl, tier, sh, (member, name, d)) in enumerate(jobs):
        p = rawio.restore(frame_path(name), tmp)
        s, raw, info = planes_of(p)
        os.remove(p)
        if masks is None:
            shp = s[0].shape
            masks = dict(subject=up(subject_b, shp), ground=up(ground_b, shp), lit=up(lit_b, shp))
        r = dict(frame=name, plane=pl, tier=tier, shutter=sh, member=member, focus=d["focus"],
                 t_ms=d["t_ms"], cam_s=d["cam_s"])
        e_c, l_c, rg, rgr = [], [], None, None
        for c, (cn, x) in enumerate(zip(CH, s)):
            subj = x[masks["subject"]]
            grd = x[masks["ground"]]
            q = np.percentile(subj, [50, 90, 99, 99.9])
            for qq, v in zip((50, 90, 99, 999), q):
                r[f"{cn}_p{qq}"] = round(float(v), 2)
            r[f"{cn}_clip15360_subj"] = float((raw[c][masks["subject"]] >= WHITE).mean())
            r[f"{cn}_clip16383_all"] = float((raw[c] >= 16383).mean())
            r[f"{cn}_ground_med"] = float(np.median(grd)) if grd.size else float("nan")
            r[f"{cn}_ground_mean"] = float(grd.mean()) if grd.size else float("nan")
            r[f"{cn}_mean_all"] = float(x.mean())
            r[f"{cn}_subj_mean"] = float(subj.mean())
            r[f"{cn}_readlim_share"] = float((subj < RN_DN ** 2 / gain).mean())
            e_c.append(lap_energy(x, gain))
            l_c.append(binmean(x, TILE))
            if cn == "G1":
                lm = masks["lit"]
                rg = (x * lm).sum(1) / np.maximum(lm.sum(1), 1)
                gm = masks["ground"]
                rgr = (x * gm).sum(1) / np.maximum(gm.sum(1), 1)
        rows.append(r)
        tiles_e.append(np.stack(e_c))
        tiles_l.append(np.stack(l_c))
        rowg.append(rg)
        rowground.append(rgr)
        keys.append((pl, tier, sh, member))
        if k % 20 == 0:
            print(f"  {k + 1}/{len(jobs)} {name} plane {pl} {tier} {sh}s m{member} "
                  f"G p99 {r['G1_p99']:.0f} ground {r['G1_ground_med']:.2f} ({time.time() - t0:.0f} s)", flush=True)
    with open(os.path.join(a.out, "frames.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(os.path.join(a.out, "tiles.npz"), energy=np.stack(tiles_e).astype(np.float32),
                        level=np.stack(tiles_l).astype(np.float32), rowg=np.stack(rowg).astype(np.float32),
                        rowground=np.stack(rowground).astype(np.float32),
                        keys=np.array([f"{k[0]}|{k[1]}|{k[2]}|{k[3]}" for k in keys]))
    print("done", len(rows), "frames", f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
