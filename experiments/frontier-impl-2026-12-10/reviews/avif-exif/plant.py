"""Review of lane avif-exif: planted container forms, to see whether the lane's Rust iloc reader
(`tests/common/mod.rs` read_avif, `one_piece`, `framed_once`) can be fooled by another iloc version,
field size, base offset or infe version, and whether ffmpeg agrees.

  python -I plant.py OLD NEW OUTDIR

OLD: a two-extent export (candidate 13 or STREHL_AVIF_EXIF=off). NEW: the same picture, one extent.
Each planted file holds the same items with the same bytes as its source (checked with heif.py); only the
container's form differs. Writes OUTDIR/<name>.avif and OUTDIR/plants.json with what each plant should
show (the Exif item's true extent count, framed once or not).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heif  # noqa: E402


def be(v, n):
    return v.to_bytes(n, "big") if n else b""


def box(kind, payload):
    return (8 + len(payload)).to_bytes(4, "big") + kind.encode("latin-1") + payload


def iloc_box(version, osz, lsz, bsz, isz, items):
    """items: [(id, method, base, [(index, offset, length)])]."""
    p = bytes([version, 0, 0, 0, (osz << 4) | lsz, (bsz << 4) | (isz if version else 0)])
    p += be(len(items), 2 if version < 2 else 4)
    for iid, method, base, exts in items:
        p += be(iid, 2 if version < 2 else 4)
        if version:
            p += be(method, 2)
        p += be(0, 2) + be(base, bsz) + be(len(exts), 2)
        for index, off, length in exts:
            if version and isz:
                p += be(index, isz)
            p += be(off, osz) + be(length, lsz)
    return box("iloc", p)


def iinf_v3(buf, f):
    h, q, e = f["_children"]["iinf"]
    version = buf[q]
    out = bytes(buf[q:q + 4]) + bytes(buf[q + 4:q + 4 + (2 if version == 0 else 4)])
    at = q + 4 + (2 if version == 0 else 4)
    for kind, bh, bq, be_ in heif.boxes(buf, at, e):
        v = buf[bq]
        assert v == 2
        iid = int.from_bytes(buf[bq + 4:bq + 6], "big")
        rest = bytes(buf[bq + 6:be_])
        out += box("infe", bytes([3]) + bytes(buf[bq + 1:bq + 4]) + iid.to_bytes(4, "big") + rest)
    return box("iinf", out)


def relayout(buf, make_iloc, replace=None):
    """Rebuild buf with meta's iloc made by make_iloc(shift) and other children replaced; extents
    keep pointing at the same bytes."""
    f = heif.parse(buf)
    mh, me = f["_meta"]
    children = heif.boxes(buf, mh + 12, me)
    replace = replace or {}

    def meta_with(iloc):
        body = bytes(buf[mh + 8:mh + 12])
        for kind, h, q, e in children:
            if kind == "iloc":
                body += iloc
            elif kind in replace:
                body += replace[kind]
            else:
                body += bytes(buf[h:e])
        return box("meta", body)

    trial = meta_with(make_iloc(0))
    shift = len(trial) - (me - mh)
    meta = meta_with(make_iloc(shift))
    assert len(meta) == len(trial)
    return bytes(buf[:mh]) + meta + bytes(buf[me:])


def spans_of(f):
    """[(id, [(abs offset, length)])] from a parse."""
    return [(e["id"], [(s[0], s[1]) for s in e["spans"]]) for e in f["items"]]


def main():
    old_b, new_b = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read()
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=False)
    old, new = heif.parse(old_b), heif.parse(new_b)
    plants = {}

    def put(name, data, source, exif_extents, framed_once, note):
        g = heif.parse(data)
        src = old if source == "old" else new
        same = [(e["id"], e["type"], e["sha256"]) for e in g["items"]] == \
               [(e["id"], e["type"], e["sha256"]) for e in src["items"]]
        ex = next(e for e in g["items"] if e["type"] == "Exif")
        assert same, name
        assert ex["extents"] == exif_extents, (name, ex["extents"])
        (out / f"{name}.avif").write_bytes(data)
        plants[name] = {"source": source, "exif_extents": exif_extents, "framed_once": framed_once,
                        "items_same_as_source": same, "heif_py": heif.verdict(g), "note": note}

    for src_name, buf, f in (("old", old_b, old), ("new", new_b, new)):
        sp = spans_of(f)
        n_exif = next(e["extents"] for e in f["items"] if e["type"] == "Exif")

        def abs_items(shift, sp=sp):
            return [(i, 0, 0, [(0, o + shift, n) for o, n in ex]) for i, ex in sp]

        put(f"{src_name}-v1", relayout(buf, lambda s: iloc_box(1, 4, 4, 0, 0, abs_items(s))), src_name,
            n_exif, True, "iloc version 1, 4/4/0/0")
        put(f"{src_name}-v1-index4", relayout(buf, lambda s: iloc_box(1, 4, 4, 0, 4, abs_items(s))),
            src_name, n_exif, True, "iloc version 1 with a 4-byte extent_index")
        put(f"{src_name}-v0-8byte", relayout(buf, lambda s: iloc_box(0, 8, 8, 0, 0, abs_items(s))),
            src_name, n_exif, True, "iloc version 0, 8-byte offsets and lengths")
        put(f"{src_name}-v2", relayout(buf, lambda s: iloc_box(2, 4, 4, 0, 0, abs_items(s))), src_name,
            n_exif, True, "iloc version 2 (4-byte item ids and count)")
        mdat_start = min(o for _, ex in sp for o, _ in ex)

        def based(shift, sp=sp):
            return [(i, 0, mdat_start + shift, [(0, o - mdat_start, n) for o, n in ex]) for i, ex in sp]

        put(f"{src_name}-base4", relayout(buf, lambda s: iloc_box(0, 4, 4, 4, 0, based(s))), src_name,
            n_exif, True, "iloc version 0 with a 4-byte base_offset (the mdat payload start)")
        put(f"{src_name}-infe3", relayout(buf, lambda s: iloc_box(0, 4, 4, 0, 0, abs_items(s)),
                                          {"iinf": iinf_v3(buf, f)}),
            src_name, n_exif, True, "infe version 3 (4-byte item ids), iloc as written")
    # The one-extent file with its Exif item split into three extents over the same bytes.
    sp = spans_of(new)

    def split3(shift):
        items = []
        for i, ex in sp:
            if any(e["id"] == i and e["type"] == "Exif" for e in new["items"]):
                (o, n), = ex
                items.append((i, 0, 0, [(0, o + shift, 4), (0, o + shift + 4, 8), (0, o + shift + 12, n - 12)]))
            else:
                items.append((i, 0, 0, [(0, o + shift, n) for o, n in ex]))
        return items

    put("new-split3", relayout(new_b, lambda s: iloc_box(0, 4, 4, 0, 0, split3(s))), "new", 3, True,
        "the new file's Exif item cut into three extents")
    (out / "plants.json").write_text(json.dumps(plants, indent=1), encoding="utf-8")
    print(json.dumps(plants, indent=1))


if __name__ == "__main__":
    main()
