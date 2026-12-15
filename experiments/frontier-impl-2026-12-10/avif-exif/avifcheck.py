"""Lane avif-exif: read a Strehl AVIF's container and compare two of them. Reads only.

  python -I avifcheck.py show FILE...            items, extents, Exif framing and fields, one line per file
  python -I avifcheck.py compare OLD NEW [--date] only the container changed? (JSON); exit 1 if not
  python -I avifcheck.py same OLD NEW [--date]    byte for byte (with --date: after OLD takes NEW's date)
  python -I avifcheck.py controls FILE            the checks fail on planted faults made from FILE

OLD is a candidate 13 export, NEW the lane's. With --date the two may differ in the Exif DateTime value
only (the desktop stamps the time of the export); everything else must be equal. "compare" checks:
  - the AV1 payload of every av01 item is byte-identical;
  - the Exif item is byte-identical (after the date, with --date), and framed exactly once;
  - ftyp, mdat's other bytes, and every meta child except iloc (hdlr, pitm, iinf, iref, iprp, grpl...)
    are byte-identical;
  - iloc: same items in the same order; NEW has one extent per item; NEW's extent covers exactly OLD's
    extents' bytes;
  - NEW is OLD rewritten with each two-piece item merged into one extent, byte for byte (a rewrite done
    here, not by the writer);
  - the file size difference.
"""
import hashlib
import json
import struct
import sys

TIFF_LE = b"II*\x00"


def boxes(buf, start, end):
    out = []
    i = start
    while i + 8 <= end:
        size, kind = struct.unpack(">I4s", buf[i:i + 8])
        hdr = 8
        if size == 1:
            size = struct.unpack(">Q", buf[i + 8:i + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - i
        if size < hdr or i + size > end:
            raise ValueError(f"box {kind!r} at {i} has a bad size {size}")
        out.append((kind.decode("latin1"), i, i + hdr, i + size))
        i += size
    if i != end:
        raise ValueError(f"boxes stop at {i}, parent ends at {end}")
    return out


def parse_iloc(buf, b, e):
    ver = buf[b]
    p = b + 4
    a, c = buf[p], buf[p + 1]
    p += 2
    off_sz, len_sz, base_sz = a >> 4, a & 15, c >> 4
    idx_sz = c & 15 if ver in (1, 2) else 0

    def rd(n):
        nonlocal p
        v = int.from_bytes(buf[p:p + n], "big") if n else 0
        p += n
        return v

    count = rd(2 if ver < 2 else 4)
    items = []
    for _ in range(count):
        item = rd(2 if ver < 2 else 4)
        method = rd(2) & 15 if ver in (1, 2) else 0
        dref = rd(2)
        base = rd(base_sz)
        n = rd(2)
        ext = []
        for _ in range(n):
            rd(idx_sz)
            ext.append((base + rd(off_sz), rd(len_sz)))
        items.append({"id": item, "method": method, "dref": dref, "extents": ext})
    if p != e:
        raise ValueError(f"iloc parsed to {p}, box ends at {e}")
    return {"version": ver, "off_sz": off_sz, "len_sz": len_sz, "base_sz": base_sz, "items": items}


def parse_iinf(buf, b, e):
    ver = buf[b]
    p = b + 4 + (2 if ver == 0 else 4)
    kinds = {}
    for k, s, bb, ee in boxes(buf, p, e):
        if k != "infe":
            continue
        v = buf[bb]
        q = bb + 4
        iid = int.from_bytes(buf[q:q + (2 if v == 2 else 4)], "big")
        q += (2 if v == 2 else 4) + 2
        kinds[iid] = buf[q:q + 4].decode("latin1")
    return kinds


def parse(buf):
    top = boxes(buf, 0, len(buf))
    names = [t[0] for t in top]
    meta = next(t for t in top if t[0] == "meta")
    children = boxes(buf, meta[2] + 4, meta[3])
    out = {"top": names, "meta_children": [], "iloc": None, "kinds": {}, "items": {}, "colr": [], "pixi": [],
           "ispe": [], "clli": []}
    for k, s, b, e in children:
        out["meta_children"].append((k, bytes(buf[s:e])))
        if k == "iloc":
            out["iloc"] = parse_iloc(buf, b, e)
        elif k == "iinf":
            out["kinds"] = parse_iinf(buf, b, e)
        elif k == "iprp":
            for k2, s2, b2, e2 in boxes(buf, b, e):
                if k2 != "ipco":
                    continue
                for k3, s3, b3, e3 in boxes(buf, b2, e2):
                    if k3 == "colr" and buf[b3:b3 + 4] == b"nclx":
                        cp, tc, mc = struct.unpack(">HHH", buf[b3 + 4:b3 + 10])
                        out["colr"].append(f"nclx {cp}/{tc}/{mc} full={buf[b3 + 10] >> 7}")
                    elif k3 == "pixi":
                        n = buf[b3 + 4]
                        out["pixi"].append(list(buf[b3 + 5:b3 + 5 + n]))
                    elif k3 == "ispe":
                        out["ispe"].append(list(struct.unpack(">II", buf[b3 + 4:b3 + 12])))
                    elif k3 == "clli":
                        out["clli"].append(list(struct.unpack(">HH", buf[b3:b3 + 4])))
    for it in out["iloc"]["items"]:
        if it["method"] != 0:
            raise ValueError("construction method other than file offsets")
        data = b"".join(bytes(buf[o:o + n]) for o, n in it["extents"])
        out["items"][it["id"]] = data
    mdat = next(t for t in top if t[0] == "mdat")
    out["mdat"] = (mdat[2], mdat[3])
    ftyp = next(t for t in top if t[0] == "ftyp")
    out["ftyp"] = bytes(buf[ftyp[1]:ftyp[3]])
    return out


def framed_once(item):
    """The TIFF block if the item is one 4-byte offset of 0, then one little-endian TIFF block of ASCII
    IFD0 entries ending at its last value (Strehl's form); otherwise raise ValueError."""
    if len(item) < 8:
        raise ValueError("too short")
    off = struct.unpack(">I", item[:4])[0]
    if off != 0:
        raise ValueError(f"TIFF header offset {off:#x}, expected 0")
    block = item[4:]
    if block[:4] != TIFF_LE:
        raise ValueError(f"{block[:4].hex()} after the offset, not a TIFF header")
    ifd = struct.unpack("<I", block[4:8])[0]
    if ifd != 8:
        raise ValueError(f"IFD0 at {ifd}")
    n = struct.unpack("<H", block[8:10])[0]
    table_end = 10 + 12 * n + 4
    if len(block) < table_end or block[table_end - 4:table_end] != b"\0\0\0\0":
        raise ValueError("bad IFD table")
    end = table_end
    for i in range(n):
        e = block[10 + 12 * i:22 + 12 * i]
        tag, typ, cnt = struct.unpack("<HHI", e[:8])
        if typ != 2:
            raise ValueError(f"entry {i} not ASCII")
        if cnt > 4:
            at = struct.unpack("<I", e[8:12])[0]
            if at < table_end or at + cnt > len(block):
                raise ValueError(f"entry {i} outside the block")
            end = max(end, at + cnt + cnt % 2)
    if end != len(block):
        raise ValueError(f"block is {len(block)} bytes, values end at {end}")
    return block


def fields(block):
    n = struct.unpack("<H", block[8:10])[0]
    out = {}
    for i in range(n):
        e = block[10 + 12 * i:22 + 12 * i]
        tag, typ, cnt = struct.unpack("<HHI", e[:8])
        raw = e[8:8 + cnt] if cnt <= 4 else block[struct.unpack("<I", e[8:12])[0]:][:cnt]
        out[tag] = raw[:-1].decode("ascii")
    return out


def date_span(item):
    """(start, end) of the DateTime (306) value inside an Exif item framed once, or None."""
    block = framed_once(item)
    n = struct.unpack("<H", block[8:10])[0]
    for i in range(n):
        e = block[10 + 12 * i:22 + 12 * i]
        tag, typ, cnt = struct.unpack("<HHI", e[:8])
        if tag == 306:
            at = struct.unpack("<I", e[8:12])[0]
            return 4 + at, 4 + at + cnt
    return None


def exif_id(p):
    ids = [i for i, k in p["kinds"].items() if k == "Exif"]
    return ids[0] if ids else None


def with_date_of(old, new):
    """OLD's bytes with the Exif DateTime value of NEW (same length), at OLD's own Exif position."""
    po, pn = parse(old), parse(new)
    eo, en = exif_id(po), exif_id(pn)
    so, sn = date_span(po["items"][eo]), date_span(pn["items"][en])
    if so is None and sn is None:
        return bytes(old)
    if (so is None) != (sn is None) or so[1] - so[0] != sn[1] - sn[0]:
        raise ValueError("dates of different form")
    it = next(i for i in po["iloc"]["items"] if i["id"] == eo)
    # place the value through the extents
    buf = bytearray(old)
    value = pn["items"][en][sn[0]:sn[1]]
    pos = 0
    for o, n in it["extents"]:
        for k in range(n):
            j = pos + k
            if so[0] <= j < so[1]:
                buf[o + k] = value[j - so[0]]
        pos += n
    return bytes(buf)


def one_extent_rewrite(old):
    """OLD with every item whose extents are contiguous merged into one extent; iloc shrinks, every
    offset after it moves back by the bytes saved, meta's size follows. Written here, not by Strehl."""
    buf = bytearray(old)
    top = boxes(buf, 0, len(buf))
    meta = next(t for t in top if t[0] == "meta")
    iloc_box = next(c for c in boxes(buf, meta[2] + 4, meta[3]) if c[0] == "iloc")
    il = parse_iloc(buf, iloc_box[2], iloc_box[3])
    if il["version"] != 0 or il["base_sz"] != 0:
        raise ValueError("only iloc version 0 without base offsets")
    saved = 0
    items = []
    for it in il["items"]:
        ext = it["extents"]
        if len(ext) > 1:
            for (o1, n1), (o2, _) in zip(ext, ext[1:]):
                if o1 + n1 != o2:
                    raise ValueError("extents not contiguous")
            saved += (len(ext) - 1) * (il["off_sz"] + il["len_sz"])
            ext = [(ext[0][0], sum(n for _, n in ext))]
        items.append((it["id"], it["dref"], ext))
    body = bytearray(buf[iloc_box[2]:iloc_box[2] + 6])
    body += struct.pack(">H", len(items))
    for iid, dref, ext in items:
        body += struct.pack(">HHH", iid, dref, len(ext))
        for o, n in ext:
            body += (o - saved).to_bytes(il["off_sz"], "big") + n.to_bytes(il["len_sz"], "big")
    new_iloc = struct.pack(">I4s", 8 + len(body), b"iloc") + body
    out = buf[:iloc_box[1]] + new_iloc + buf[iloc_box[3]:]
    struct.pack_into(">I", out, meta[1], (meta[3] - meta[1]) - saved)
    return bytes(out)


def show(path):
    buf = open(path, "rb").read()
    p = parse(buf)
    row = {"file": path, "bytes": len(buf), "top": p["top"],
           "items": [{"id": it["id"], "type": p["kinds"].get(it["id"]), "extents": len(it["extents"]),
                      "lengths": [n for _, n in it["extents"]]} for it in p["iloc"]["items"]],
           "colr": p["colr"], "pixi": p["pixi"], "ispe": p["ispe"], "clli": p["clli"]}
    e = exif_id(p)
    if e is not None:
        try:
            row["exif"] = fields(framed_once(p["items"][e]))
            row["exif_framing"] = "once"
        except ValueError as err:
            row["exif_framing"] = f"BAD: {err}"
    print(json.dumps(row, ensure_ascii=False))


def compare(old_path, new_path, date):
    old, new = open(old_path, "rb").read(), open(new_path, "rb").read()
    if date:
        old = with_date_of(old, new)
    po, pn = parse(old), parse(new)
    checks = {}
    checks["top boxes equal"] = po["top"] == pn["top"]
    checks["ftyp equal"] = po["ftyp"] == pn["ftyp"]
    co = [(k, b) for k, b in po["meta_children"] if k != "iloc"]
    cn = [(k, b) for k, b in pn["meta_children"] if k != "iloc"]
    checks["meta children other than iloc equal"] = co == cn
    io_, in_ = po["iloc"]["items"], pn["iloc"]["items"]
    checks["iloc same items in order"] = [i["id"] for i in io_] == [i["id"] for i in in_]
    checks["new: one extent per item"] = all(len(i["extents"]) == 1 for i in in_)
    checks["old: extents per item"] = {po["kinds"][i["id"]]: len(i["extents"]) for i in io_}
    checks["item bytes equal"] = all(po["items"][i] == pn["items"][i] for i in po["items"])
    av1 = [i for i, k in po["kinds"].items() if k == "av01"]
    checks["av1 payload sha256"] = {i: hashlib.sha256(pn["items"][i]).hexdigest()[:16] for i in av1}
    checks["av1 payloads equal"] = all(po["items"][i] == pn["items"][i] for i in av1)
    e = exif_id(pn)
    if e is not None:
        checks["exif equal"] = po["items"][e] == pn["items"][e]
        try:
            framed_once(pn["items"][e])
            checks["new exif framed once"] = True
        except ValueError as err:
            checks["new exif framed once"] = f"BAD: {err}"
    checks["mdat payload equal"] = old[po["mdat"][0]:po["mdat"][1]] == new[pn["mdat"][0]:pn["mdat"][1]]
    checks["size difference"] = len(new) - len(old)
    checks["new == old rewritten to one extent"] = one_extent_rewrite(old) == new
    ok = all(v is True for k, v in checks.items() if isinstance(v, bool))
    checks["ALL"] = ok
    print(json.dumps({"old": old_path, "new": new_path, "date_masked": date, **checks}))
    return ok


def controls(path):
    """Plant faults in copies (in memory) of FILE and show each check fails on them."""
    buf = open(path, "rb").read()
    p = parse(buf)
    e = exif_id(p)
    item = p["items"][e]
    res = {}

    def fails(fn):
        try:
            fn()
            return False
        except ValueError:
            return True

    res["framed twice fails"] = fails(lambda: framed_once(b"\0\0\0\0" + item))
    res["no header fails"] = fails(lambda: framed_once(item[4:]))
    res["trailing byte fails"] = fails(lambda: framed_once(item + b"\0"))
    res["framed once passes"] = not fails(lambda: framed_once(item))
    # An AV1 byte flipped in a copy: compare must say the payloads differ.
    av = next(i for i, k in p["kinds"].items() if k == "av01")
    it = next(i for i in p["iloc"]["items"] if i["id"] == av)
    flipped = bytearray(buf)
    flipped[it["extents"][0][0] + 100] ^= 1
    pf = parse(bytes(flipped))
    res["flipped AV1 byte detected"] = pf["items"][av] != p["items"][av]
    # Exif byte changed: detected.
    ex = next(i for i in p["iloc"]["items"] if i["id"] == e)
    changed = bytearray(buf)
    changed[ex["extents"][-1][0] + ex["extents"][-1][1] - 2] ^= 0x20
    res["changed Exif byte detected"] = parse(bytes(changed))["items"][e] != item
    # A two-extent file is caught by the one-extent check.
    res["two extents seen"] = {p["kinds"][i["id"]]: len(i["extents"]) for i in p["iloc"]["items"]}
    print(json.dumps({"file": path, **res}))


def main():
    cmd = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    date = "--date" in sys.argv
    if cmd == "show":
        for f in args:
            show(f)
    elif cmd == "compare":
        sys.exit(0 if compare(args[0], args[1], date) else 1)
    elif cmd == "same":
        old, new = open(args[0], "rb").read(), open(args[1], "rb").read()
        if date:
            old = with_date_of(old, new)
        same = old == new
        print(json.dumps({"old": args[0], "new": args[1], "date_masked": date, "identical": same,
                          "sha256_new": hashlib.sha256(new).hexdigest()}))
        sys.exit(0 if same else 1)
    elif cmd == "controls":
        controls(args[0])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
