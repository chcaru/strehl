"""From the rebuilt ecb4d84b version, undo the earlier edits (records as lists; the summary naming the
file looked for) and check the result against 4e5a6d25, the script the macro and SF arms ran."""
import hashlib
import pathlib

v = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\build_photos-ecb4d84b.py').read_text(encoding='utf-8')
pairs = [
    ('''            print(
                f"[{album.id}] SDR sizes still tone-mapped from the HDR file: "
                + ", ".join(f"{pid} (looked for {name})" for pid, name in tone_mapped)
            )''',
     '''            print(f"[{album.id}] SDR sizes still tone-mapped from the HDR file: {', '.join(tone_mapped)}")'''),
    ('''            if twin is not None:
                if (cached_twin or {}).get("used"):
                    from_sdr.append(pid)
                else:
                    tone_mapped.append((pid, twin.name))
            continue''',
     '''            if twin is not None:
                (from_sdr if (cached_twin or {}).get("used") else tone_mapped).append(pid)
            continue'''),
    ('''        if twin is not None:
            if use_twin:
                from_sdr.append(pid)
            else:
                tone_mapped.append((pid, twin.name))
''',
     '''        if twin is not None:
            (from_sdr if use_twin else tone_mapped).append(pid)
'''),
    ('tone_mapped: list[tuple[str, str]] = []', 'tone_mapped: list[str] = []'),
    ('''    """Strehl's export records by file content (one file's bytes can be
    recorded more than once), and its versions by id. None when Strehl's record
    cannot be read on this machine."""
    if "value" not in _STREHL_HISTORY:
        value = None
        path = STREHL_DIR / "projects.json" if STREHL_DIR else None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            exports: dict = {}
            for e in data.get("photo_exports", []):
                exports.setdefault((e["bytes"], e["sha256"]), []).append(e)
            value = {
                "exports": exports,
                "versions": {v["id"]: v for v in data.get("photo_versions", [])},
            }''',
     '''    """Strehl's export records by file content, and its versions by id. None
    when Strehl's record cannot be read on this machine."""
    if "value" not in _STREHL_HISTORY:
        value = None
        path = STREHL_DIR / "projects.json" if STREHL_DIR else None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            value = {
                "exports": {
                    (e["bytes"], e["sha256"]): e for e in data.get("photo_exports", [])
                },
                "versions": {v["id"]: v for v in data.get("photo_versions", [])},
            }'''),
]
for new, old in pairs:
    assert v.count(new) == 1, new[:70]
    v = v.replace(new, old)
start = v.index('    hdr_recs = history["exports"]')
end = v.index('\n\n\ndef dominant_color')
old_tail = '''    hdr_rec = history["exports"].get((src.stat().st_size, sha256_file(src)))
    sdr_rec = history["exports"].get((sdr.stat().st_size, sha256_file(sdr)))
    for name, rec in ((src.name, hdr_rec), (sdr.name, sdr_rec)):
        if rec is None:
            return no(f"Strehl's export history has no record of {name} as it is now, so the pair cannot be checked.")
    settings = sdr_rec.get("settings", {})
    if settings.get("hdr") or settings.get("color_space") != "srgb" or settings.get("format") != "avif":
        return no(f"Strehl recorded {sdr.name} as something other than an sRGB SDR AVIF.")
    if hdr_rec["version"] == sdr_rec["version"]:
        return True, f"uses {sdr.name}, exported from the same edits as {src.name}."
    a, b = strehl_edits(hdr_rec["version"]), strehl_edits(sdr_rec["version"])
    same = (
        a is not None
        and b is not None
        and a.get("recipe") == b.get("recipe")
        and all(
            a["version"].get(k) == b["version"].get(k)
            for k in ("photo", "decoded_source", "loaded_sha256")
        )
    )
    if same:
        return True, f"uses {sdr.name}: the same edits as {src.name}, saved twice."
    versions = history["versions"]
    return no(
        f"{sdr.name} was exported from the edits of {_when(versions.get(sdr_rec['version']))} "
        f"and {src.name} from those of {_when(versions.get(hdr_rec['version']))}: they are "
        f"different pictures. Export both again together."
    )'''
v = v[:start] + old_tail + v[end:]
print('4e5a6d25 reconstruction crlf', hashlib.sha256(v.replace('\n', '\r\n').encode('utf-8')).hexdigest()[:8])
pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\build_photos-4e5a6d25.py').write_text(v, encoding='utf-8', newline='')
