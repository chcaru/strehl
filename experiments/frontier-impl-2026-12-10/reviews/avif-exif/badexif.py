"""Review of lane avif-exif: wrongly framed Exif items, as failing inputs for the framing checks.

  python -I badexif.py NEW OUTDIR

NEW: a one-extent export whose mdat holds the Exif item first, then the AV1 payload. Writes, each in one
extent: twice.avif (two 4-byte offsets, then the block), bare.avif (the block with no offset),
offset2.avif (offset 2, two pad bytes, then the block: legal HEIF, not Strehl's form) and
trailing.avif (one byte after the block).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heif  # noqa: E402
from plant import iloc_box, relayout  # noqa: E402


def with_exif(buf, exif):
    f = heif.parse(buf)
    ex = next(e for e in f["items"] if e["type"] == "Exif")
    av = next(e for e in f["items"] if e["type"] == "av01")
    (eo, en), = ex["spans"]
    (ao, an), = av["spans"]
    assert eo + en == ao, "Exif first, then the payload"
    mdat_h = eo - 8
    delta = len(exif) - en
    body = exif + av["_data"]
    head = bytes(buf[:mdat_h])
    tail_mdat = (8 + len(body)).to_bytes(4, "big") + b"mdat" + body

    def make(shift):
        return iloc_box(0, 4, 4, 0, 0, [(ex["id"], 0, 0, [(0, eo + shift, len(exif))]),
                                        (av["id"], 0, 0, [(0, ao + shift + delta, an)])])
    # iloc length does not change; rebuild meta with the new lengths, then append the new mdat.
    out = relayout(head + bytes(buf[mdat_h:]), make)
    mdat_at = [h for k, h, q, e in heif.boxes(out, 0, len(out)) if k == "mdat"][0]
    return out[:mdat_at] + tail_mdat


def main():
    buf = open(sys.argv[1], "rb").read()
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=False)
    item = next(e for e in heif.parse(buf)["items"] if e["type"] == "Exif")["_data"]
    block = item[4:]
    for name, exif in (("twice", b"\0\0\0\0" + item), ("bare", block),
                       ("offset2", b"\0\0\0\2\0\0" + block), ("trailing", item + b"\0")):
        data = with_exif(buf, exif)
        f = heif.parse(data)
        assert next(e for e in f["items"] if e["type"] == "Exif")["_data"] == exif, name
        assert next(e for e in f["items"] if e["type"] == "av01")["sha256"] == \
            next(e for e in heif.parse(buf)["items"] if e["type"] == "av01")["sha256"], name
        (out / f"{name}.avif").write_bytes(data)
        print(name, heif.verdict(f), next(e for e in f["items"] if e["type"] == "Exif")["exif"].get("problems"))


if __name__ == "__main__":
    main()
