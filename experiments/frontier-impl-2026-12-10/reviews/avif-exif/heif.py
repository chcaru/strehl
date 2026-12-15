"""Review of lane avif-exif: an AVIF/HEIF reader of the reviewer's own, written from the ISOBMFF/HEIF
box layouts and the TIFF 6.0 layout, without the lane's helpers.

  python -I heif.py show FILE...           print the parse of each file as JSON
  python -I heif.py compare OLD NEW        what differs between two files, and whether the
                                           difference is only the Exif item's iloc extents
  python -I heif.py merge OLD OUT          rewrite OLD with every item's adjacent extents merged

Exit codes: show 0 if every file is a valid one-extent, framed-once file, else 1. compare 0 if NEW is
OLD with only the extent layout changed (optionally after --date-from NEW), else 1.
"""
import hashlib
import json
import struct
import sys

TIFF_TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4, 16: 8,
                  17: 8, 18: 8}


class Bad(Exception):
    pass


def u(buf, at, n):
    if at + n > len(buf):
        raise Bad(f"read of {n} bytes at {at} runs past {len(buf)}")
    return int.from_bytes(buf[at:at + n], "big")


def boxes(buf, start, end):
    """(type, header start, payload start, end) for each box in buf[start:end]."""
    out = []
    at = start
    while at < end:
        if end - at < 8:
            raise Bad(f"{end - at} stray bytes at {at}")
        size = u(buf, at, 4)
        kind = bytes(buf[at + 4:at + 8]).decode("latin-1")
        head = 8
        if size == 1:
            size = u(buf, at + 8, 8)
            head = 16
        elif size == 0:
            size = end - at
        if size < head or at + size > end:
            raise Bad(f"box {kind!r} at {at} has size {size}, parent ends at {end}")
        out.append((kind, at, at + head, at + size))
        at += size
    return out


def full(buf, payload):
    return buf[payload], u(buf, payload + 1, 3), payload + 4


def parse_iloc(buf, p, end):
    version, _, at = full(buf, p)
    if version > 2:
        raise Bad(f"iloc version {version}")
    offset_size, length_size = buf[at] >> 4, buf[at] & 15
    base_size, index_size = buf[at + 1] >> 4, buf[at + 1] & 15
    if version == 0:
        index_size = 0
    for name, s in (("offset", offset_size), ("length", length_size), ("base", base_size),
                    ("index", index_size)):
        if s not in (0, 4, 8):
            raise Bad(f"iloc {name}_size {s}")
    at += 2
    n = u(buf, at, 2 if version < 2 else 4)
    at += 2 if version < 2 else 4
    items = []
    for _ in range(n):
        iid = u(buf, at, 2 if version < 2 else 4)
        at += 2 if version < 2 else 4
        method = 0
        if version in (1, 2):
            method = u(buf, at, 2) & 15
            at += 2
        dref = u(buf, at, 2)
        at += 2
        base = u(buf, at, base_size) if base_size else 0
        at += base_size
        count = u(buf, at, 2)
        at += 2
        extents = []
        for _ in range(count):
            index = u(buf, at, index_size) if index_size else None
            at += index_size
            off = u(buf, at, offset_size) if offset_size else 0
            at += offset_size
            length = u(buf, at, length_size) if length_size else None
            at += length_size
            extents.append({"index": index, "offset": off, "length": length})
        items.append({"id": iid, "method": method, "dref": dref, "base": base, "extents": extents})
    if at != end:
        raise Bad(f"iloc has {end - at} bytes left over")
    return {"version": version, "sizes": [offset_size, length_size, base_size, index_size], "items": items}


def parse_iinf(buf, p, end):
    version, _, at = full(buf, p)
    n = u(buf, at, 2 if version == 0 else 4)
    at += 2 if version == 0 else 4
    entries = []
    for kind, h, q, e in boxes(buf, at, end):
        if kind != "infe":
            raise Bad(f"{kind} in iinf")
        v, flags, r = full(buf, q)
        if v < 2:
            raise Bad(f"infe version {v}")
        iid = u(buf, r, 2 if v == 2 else 4)
        r += 2 if v == 2 else 4
        protection = u(buf, r, 2)
        r += 2
        item_type = bytes(buf[r:r + 4]).decode("latin-1")
        r += 4
        z = buf.index(0, r, e)
        name = bytes(buf[r:z]).decode("utf-8", "replace")
        entries.append({"id": iid, "type": item_type, "protection": protection, "name": name,
                        "hidden": bool(flags & 1), "infe_version": v})
    if len(entries) != n:
        raise Bad(f"iinf says {n} entries, holds {len(entries)}")
    return entries


def parse_iref(buf, p, end):
    version, _, at = full(buf, p)
    w = 2 if version == 0 else 4
    refs = []
    for kind, h, q, e in boxes(buf, at, end):
        src = u(buf, q, w)
        count = u(buf, q + w, 2)
        to = [u(buf, q + w + 2 + i * w, w) for i in range(count)]
        if q + w + 2 + count * w != e:
            raise Bad(f"iref {kind} size")
        refs.append({"type": kind, "from": src, "to": to})
    return refs


def parse_iprp(buf, p, end):
    ipco, ipma = None, []
    for kind, h, q, e in boxes(buf, p, end):
        if kind == "ipco":
            ipco = []
            for k2, h2, q2, e2 in boxes(buf, q, e):
                prop = {"type": k2, "bytes": bytes(buf[h2:e2]).hex()}
                if k2 == "ispe":
                    prop["size"] = [u(buf, q2 + 4, 4), u(buf, q2 + 8, 4)]
                elif k2 == "colr" and buf[q2:q2 + 4] == b"nclx":
                    prop["nclx"] = [u(buf, q2 + 4, 2), u(buf, q2 + 6, 2), u(buf, q2 + 8, 2),
                                    bool(buf[q2 + 10] & 0x80)]
                elif k2 == "pixi":
                    nch = buf[q2 + 4]
                    prop["depths"] = list(buf[q2 + 5:q2 + 5 + nch])
                elif k2 == "clli":
                    prop["clli"] = [u(buf, q2, 2), u(buf, q2 + 2, 2)]
                ipco.append(prop)
        elif kind == "ipma":
            version, flags, at = full(buf, q)
            n = u(buf, at, 4)
            at += 4
            for _ in range(n):
                w = 2 if version < 1 else 4
                iid = u(buf, at, w)
                at += w
                count = buf[at]
                at += 1
                assoc = []
                for _ in range(count):
                    if flags & 1:
                        v = u(buf, at, 2)
                        at += 2
                        assoc.append([bool(v & 0x8000), v & 0x7FFF])
                    else:
                        v = buf[at]
                        at += 1
                        assoc.append([bool(v & 0x80), v & 0x7F])
                ipma.append({"id": iid, "props": assoc})
            if at != e:
                raise Bad("ipma size")
    return ipco, ipma


def tiff_fields(block):
    """Every IFD entry of a TIFF block, following IFD0's chain and the Exif/GPS sub-IFDs. Returns
    (fields, end of the last byte any structure or value uses, problems)."""
    problems = []
    if len(block) < 8:
        raise Bad("TIFF block shorter than its header")
    order = bytes(block[:2])
    if order == b"II":
        e = "little"
    elif order == b"MM":
        e = "big"
    else:
        raise Bad(f"byte order {order!r}")

    def g(at, n):
        if at + n > len(block):
            raise Bad(f"TIFF read at {at}+{n} past {len(block)}")
        return int.from_bytes(block[at:at + n], e)

    if g(2, 2) != 42:
        raise Bad("TIFF magic is not 42")
    used_end = 8
    fields = []
    queue = [("IFD0", g(4, 4))]
    seen = set()
    while queue:
        name, at = queue.pop(0)
        if at == 0:
            continue
        if at in seen:
            raise Bad(f"IFD loop at {at}")
        seen.add(at)
        if at < 8 or at % 2:
            problems.append(f"{name} at odd or header offset {at}")
        count = g(at, 2)
        table_end = at + 2 + 12 * count + 4
        used_end = max(used_end, table_end)
        for i in range(count):
            q = at + 2 + 12 * i
            tag, typ, n = g(q, 2), g(q + 2, 2), g(q + 4, 4)
            size = TIFF_TYPE_SIZE.get(typ)
            if size is None:
                raise Bad(f"{name} tag {tag} type {typ}")
            total = size * n
            if total > 4:
                vat = g(q + 8, 4)
                if vat + total > len(block):
                    raise Bad(f"{name} tag {tag} value {vat}+{total} past the block ({len(block)})")
                used_end = max(used_end, vat + total + (total % 2))
                raw = bytes(block[vat:vat + total])
            else:
                raw = bytes(block[q + 8:q + 8 + total])
            if typ == 2:
                if not raw.endswith(b"\0"):
                    problems.append(f"{name} tag {tag} ASCII not NUL-terminated")
                value = raw.rstrip(b"\0").decode("latin-1")
                if any(c > 0x7F for c in raw):
                    problems.append(f"{name} tag {tag} has non-ASCII bytes")
            elif typ in (3, 4) and n == 1:
                value = int.from_bytes(raw, e)
            else:
                value = raw.hex()
            fields.append({"ifd": name, "tag": tag, "type": typ, "count": n, "value": value})
            if tag in (34665, 34853) and typ in (4, 13):
                queue.append(("Exif" if tag == 34665 else "GPS", int.from_bytes(raw, e)))
        nxt = g(at + 2 + 12 * count, 4)
        if nxt:
            queue.append((f"{name}+next", nxt))
    return fields, used_end, problems


def exif_check(item):
    """Is this HEIF Exif item framed exactly once? Strict: offset 0, a TIFF header right after the 4
    bytes, no second framing header, the block ending where its last value ends."""
    out = {"item_bytes": len(item)}
    if len(item) < 4:
        out["framed_once"] = False
        out["problem"] = "shorter than the 4-byte offset"
        return out
    off = int.from_bytes(item[:4], "big")
    out["tiff_header_offset"] = off
    block = item[4 + off:]
    out["starts"] = bytes(item[:12]).hex()
    problems = []
    if off != 0:
        problems.append(f"offset {off} (legal, not what Strehl means to write)")
    if item[4:8] == b"\0\0\0\0":
        problems.append("a second 4-byte offset follows the first: framed twice")
    if not (block[:4] in (b"II*\0", b"MM\0*")):
        problems.append(f"no TIFF header at 4+{off}: {bytes(block[:4]).hex()}")
        out["framed_once"] = False
        out["problems"] = problems
        return out
    try:
        fields, end, more = tiff_fields(block)
    except Bad as err:
        out["framed_once"] = False
        out["problems"] = problems + [f"TIFF: {err}"]
        return out
    problems += more
    if end != len(block):
        problems.append(f"block {len(block)} bytes, structures and values end at {end}")
    out["block_sha256"] = hashlib.sha256(block).hexdigest()
    out["block_bytes"] = len(block)
    out["fields"] = {f"{f['ifd']}:{f['tag']}": f["value"] for f in fields}
    out["problems"] = problems
    out["framed_once"] = not problems
    return out


def parse(buf):
    top = boxes(buf, 0, len(buf))
    kinds = [k for k, *_ in top]
    if kinds[0] != "ftyp":
        raise Bad("first box is not ftyp")
    f = {"top": kinds, "size": len(buf)}
    _, h, p, e = top[0]
    f["ftyp"] = {"major": bytes(buf[p:p + 4]).decode("latin-1"), "minor": u(buf, p + 4, 4),
                 "compatible": [bytes(buf[i:i + 4]).decode("latin-1") for i in range(p + 8, e, 4)]}
    metas = [t for t in top if t[0] == "meta"]
    if len(metas) != 1:
        raise Bad(f"{len(metas)} meta boxes")
    _, mh, mp, me = metas[0]
    version, flags, at = full(buf, mp)
    children = boxes(buf, at, me)
    f["meta_children"] = [k for k, *_ in children]
    f["_meta"] = (mh, me)
    f["_children"] = {k: (h, q, e) for k, h, q, e in children}
    iloc = iinf = iref = None
    ipco, ipma = None, []
    idat = None
    for k, h, q, e in children:
        if k == "hdlr":
            f["handler"] = bytes(buf[q + 8:q + 12]).decode("latin-1")
        elif k == "pitm":
            v, _, r = full(buf, q)
            f["primary"] = u(buf, r, 2 if v == 0 else 4)
        elif k == "iloc":
            iloc = parse_iloc(buf, q, e)
        elif k == "iinf":
            iinf = parse_iinf(buf, q, e)
        elif k == "iref":
            iref = parse_iref(buf, q, e)
        elif k == "iprp":
            ipco, ipma = parse_iprp(buf, q, e)
        elif k == "idat":
            idat = (q, e)
    f["iloc"] = {"version": iloc["version"], "sizes": iloc["sizes"]}
    names = {x["id"]: x for x in iinf}
    f["items"] = []
    mdats = [(q, e) for k, h, q, e in top if k == "mdat"]
    for it in iloc["items"]:
        if it["id"] not in names:
            raise Bad(f"iloc item {it['id']} has no infe")
        data = bytearray()
        spans = []
        for ex in it["extents"]:
            if it["method"] == 0:
                start = it["base"] + ex["offset"]
                length = ex["length"] if ex["length"] else len(buf) - start
                if not any(q <= start and start + length <= e for q, e in mdats):
                    raise Bad(f"item {it['id']} extent {start}+{length} not inside an mdat")
                data += buf[start:start + length]
                spans.append([start, length])
            elif it["method"] == 1:
                q, e = idat
                start = q + it["base"] + ex["offset"]
                data += buf[start:start + ex["length"]]
                spans.append(["idat", start, ex["length"]])
            else:
                raise Bad(f"construction method {it['method']}")
        entry = {"id": it["id"], "type": names[it["id"]]["type"], "extents": len(it["extents"]),
                 "spans": spans, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                 "name": names[it["id"]]["name"], "hidden": names[it["id"]]["hidden"]}
        if entry["type"] == "Exif":
            entry["exif"] = exif_check(bytes(data))
        entry["_data"] = bytes(data)
        f["items"].append(entry)
    located = {x["id"] for x in iloc["items"]}
    f["unlocated"] = [x["id"] for x in iinf if x["id"] not in located and x["type"] != "grid"]
    f["iref"] = iref or []
    f["ipco"] = [{k: v for k, v in p.items() if k != "bytes"} for p in (ipco or [])]
    f["ipma"] = ipma
    # Consistency: the Exif item describes (cdsc) the primary item; every iref names real items.
    ids = {x["id"] for x in iinf}
    problems = []
    for r in f["iref"]:
        if r["from"] not in ids or any(t not in ids for t in r["to"]):
            problems.append(f"iref {r} names a missing item")
    for e in f["items"]:
        if e["type"] == "Exif":
            if not any(r["type"] == "cdsc" and r["from"] == e["id"] and f.get("primary") in r["to"]
                       for r in f["iref"]):
                problems.append("the Exif item has no cdsc reference to the primary item")
    f["consistency_problems"] = problems
    # Where every extent of every item lies; check none overlaps and mdat is covered exactly.
    spans = sorted(s for e in f["items"] for s in e["spans"] if s[0] != "idat")
    for a, b in zip(spans, spans[1:]):
        if a[0] + a[1] > b[0]:
            problems.append(f"extents overlap: {a} {b}")
    covered = sum(s[1] for s in spans)
    f["mdat_payload_bytes"] = sum(e - q for q, e in mdats)
    if covered != f["mdat_payload_bytes"]:
        problems.append(f"extents cover {covered} of {f['mdat_payload_bytes']} mdat bytes")
    f["_mdat"] = b"".join(bytes(buf[q:e]) for q, e in mdats)
    return f


def public(f):
    out = {k: v for k, v in f.items() if not k.startswith("_")}
    out["items"] = [{k: v for k, v in e.items() if not k.startswith("_")} for e in f["items"]]
    return out


def verdict(f):
    exif = [e for e in f["items"] if e["type"] == "Exif"]
    return {"one_extent_each": all(e["extents"] == 1 for e in f["items"]),
            "exif_items": len(exif),
            "exif_framed_once": all(e["exif"]["framed_once"] for e in exif) if exif else None,
            "consistent": not f["consistency_problems"]}


def merge(buf):
    """Old file with every item's adjacent extents merged, iloc rewritten as avif-serialize 0.8.9
    would (version 0, 4-byte offsets and lengths, no base), offsets moved back by what iloc lost."""
    f = parse(buf)
    mh, me = f["_meta"]
    h, q, e = f["_children"]["iloc"]
    old_iloc = parse_iloc(buf, q, e)
    if old_iloc["version"] != 0 or old_iloc["sizes"][:3] != [4, 4, 0]:
        raise Bad("not the iloc form avif-serialize writes")
    merged = []
    for it in old_iloc["items"]:
        exts = []
        for ex in it["extents"]:
            if exts and exts[-1][0] + exts[-1][1] == ex["offset"]:
                exts[-1][1] += ex["length"]
            else:
                exts.append([ex["offset"], ex["length"]])
        merged.append((it["id"], exts))
    removed = 8 * (sum(len(it["extents"]) for it in old_iloc["items"]) - sum(len(x) for _, x in merged))
    body = bytearray(b"\0\0\0\0" + bytes([0x44, 0]) + len(merged).to_bytes(2, "big"))
    for iid, exts in merged:
        body += iid.to_bytes(2, "big") + b"\0\0" + len(exts).to_bytes(2, "big")
        for off, length in exts:
            if off < me:
                raise Bad("an extent before the end of meta")
            body += (off - removed).to_bytes(4, "big") + length.to_bytes(4, "big")
    new_iloc = (8 + len(body)).to_bytes(4, "big") + b"iloc" + body
    assert len(new_iloc) == e - h - removed
    meta = bytearray(buf[mh:me])
    meta[h - mh:e - mh] = new_iloc
    if u(buf, mh, 4) == 1:
        raise Bad("large meta")
    meta[0:4] = (len(meta)).to_bytes(4, "big")
    return bytes(buf[:mh]) + bytes(meta) + bytes(buf[me:])


def compare(old_b, new_b, date_from_new=False):
    old, new = parse(old_b), parse(new_b)
    r = {}
    if date_from_new:
        oe = next(e for e in old["items"] if e["type"] == "Exif")
        ne = next(e for e in new["items"] if e["type"] == "Exif")
        od = oe["exif"].get("fields", {}).get("IFD0:306")
        nd = ne["exif"].get("fields", {}).get("IFD0:306")
        r["dates"] = [od, nd]
        if od and nd and od != nd:
            ob, nb = od.encode(), nd.encode()
            assert len(ob) == len(nb) and old_b.count(ob) == 1, "date string not unique in the old file"
            old_b = old_b.replace(ob, nb)
            old = parse(old_b)
    r["size_old"], r["size_new"] = len(old_b), len(new_b)
    r["size_difference"] = len(new_b) - len(old_b)
    r["top_equal"] = old["top"] == new["top"]
    r["ftyp_equal"] = old_b[:u(old_b, 0, 4)] == new_b[:u(new_b, 0, 4)]
    oc, nc = old["_children"], new["_children"]
    r["meta_children_equal_order"] = old["meta_children"] == new["meta_children"]
    r["meta_children_differing"] = [k for k in old["meta_children"]
                                    if bytes(old_b[oc[k][0]:oc[k][2]]) != bytes(new_b[nc[k][0]:nc[k][2]])]
    r["meta_size_difference"] = (new["_meta"][1] - new["_meta"][0]) - (old["_meta"][1] - old["_meta"][0])
    r["iloc_size_difference"] = (nc["iloc"][2] - nc["iloc"][0]) - (oc["iloc"][2] - oc["iloc"][0])
    r["extents_old"] = {e["type"]: e["extents"] for e in old["items"]}
    r["extents_new"] = {e["type"]: e["extents"] for e in new["items"]}
    r["items_equal"] = [(e["id"], e["type"], e["sha256"]) for e in old["items"]] == \
                       [(e["id"], e["type"], e["sha256"]) for e in new["items"]]
    r["mdat_payload_equal"] = old["_mdat"] == new["_mdat"]
    r["av01_sha256"] = [e["sha256"][:16] for e in new["items"] if e["type"] == "av01"]
    r["new_verdict"] = verdict(new)
    r["old_verdict"] = verdict(old)
    try:
        r["new_equals_old_merged"] = merge(old_b) == new_b
    except Bad as err:
        r["new_equals_old_merged"] = f"no: {err}"
    r["ALL"] = bool(r["top_equal"] and r["ftyp_equal"] and r["meta_children_equal_order"]
                    and r["meta_children_differing"] == ["iloc"] and r["items_equal"]
                    and r["mdat_payload_equal"] and r["new_verdict"]["one_extent_each"]
                    and r["new_verdict"]["exif_framed_once"] and r["new_verdict"]["consistent"]
                    and r["size_difference"] == r["meta_size_difference"] == r["iloc_size_difference"]
                    and r["new_equals_old_merged"] is True)
    return r


def main():
    cmd = sys.argv[1]
    if cmd == "show":
        ok = True
        for path in sys.argv[2:]:
            buf = open(path, "rb").read()
            try:
                f = parse(buf)
                v = verdict(f)
                print(json.dumps({"file": path, "verdict": v, **public(f)}, default=str))
                ok &= v["one_extent_each"] and bool(v["exif_framed_once"]) and v["consistent"]
            except Bad as err:
                print(json.dumps({"file": path, "unreadable": str(err)}))
                ok = False
        sys.exit(0 if ok else 1)
    if cmd == "compare":
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        r = compare(open(args[0], "rb").read(), open(args[1], "rb").read(), "--date-from-new" in sys.argv)
        print(json.dumps({"old": args[0], "new": args[1], **r}))
        sys.exit(0 if r["ALL"] else 1)
    if cmd == "merge":
        open(sys.argv[3], "xb").write(merge(open(sys.argv[2], "rb").read()))
        sys.exit(0)
    sys.exit(2)


if __name__ == "__main__":
    main()
