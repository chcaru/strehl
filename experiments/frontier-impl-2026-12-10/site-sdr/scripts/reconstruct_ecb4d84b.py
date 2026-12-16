"""Rebuild the two earlier new-script versions from the final one by undoing this lane's later edits,
and check them against the SHA-256 recorded when each ran."""
import hashlib
import pathlib

raw = pathlib.Path(r'C:\strehl-scratch\impl\wt\site-sdr\tools\photos\build_photos.py').read_bytes()
print('final', hashlib.sha256(raw).hexdigest()[:8], 'crlf' if b'\r\n' in raw else 'lf')
final = raw.decode('utf-8').replace('\r\n', '\n')

# Edit 6 (one export only), undone.
e6 = [
    ('''in its name (see sdr_twin_path). Its SDR tiers are then resized from that file
instead of the tone map, once Strehl's export history shows that one export of
one version of the edits wrote both files (check_sdr_twin). Everything else
builds as before.''',
     '''in its name (see sdr_twin_path). Its SDR tiers are then resized from that file
instead of the tone map, once Strehl's export history shows that both files
hold the same edits (check_sdr_twin). Everything else builds as before.'''),
    ('''    why. It may when Strehl recorded both files, as they are now, as written by
    one export of one version of the edits, and the SDR file is an sRGB SDR
    picture of the same frame, no smaller than the largest tier needs."""''',
     '''    why. It may when Strehl recorded both files, as they are now, as exports of
    the same edits of the same photograph, and the SDR file is an sRGB SDR
    picture of the same frame, no smaller than the largest tier needs."""'''),
    ('''    # One export batch records all its files against one version of the edits.
    hdr_versions = {r["version"] for r in hdr_recs}
    sdr_versions = {r["version"] for r in sdr_recs}
    if hdr_versions & sdr_versions:
        return True, f"uses {sdr.name}, exported with {src.name} from the same edits."

    # Separate exports. Even of the same saved edits they need not be the same
    # picture: Strehl's development changes between builds, and the record does
    # not say which build wrote a file.
    def edits(version_id: str) -> Optional[str]:
        saved = strehl_edits(version_id)
        if saved is None:
            return None
        keys = ("photo", "decoded_source", "loaded_sha256")
        return json.dumps([saved.get("recipe"), [saved["version"].get(k) for k in keys]], sort_keys=True)

    hdr_edits = {edits(v) for v in hdr_versions} - {None}
    same = bool(hdr_edits & ({edits(v) for v in sdr_versions} - {None}))
    versions = history["versions"]

    def newest(ids: set) -> str:
        return _when(max((versions.get(v) or {} for v in ids), key=lambda v: v.get("created", 0)))

    what = "the same edits, but in separate exports" if same else "different edits"
    return no(
        f"{sdr.name} and {src.name} were exported from {what} (saved {newest(sdr_versions)} "
        f"and {newest(hdr_versions)}), so they may be different pictures. Export both again together."
    )''',
     '''    hdr_versions = {r["version"] for r in hdr_recs}
    sdr_versions = {r["version"] for r in sdr_recs}
    if hdr_versions & sdr_versions:
        return True, f"uses {sdr.name}, exported from the same edits as {src.name}."

    def edits(version_id: str) -> Optional[tuple]:
        saved = strehl_edits(version_id)
        if saved is None:
            return None
        identity = tuple(
            json.dumps(saved["version"].get(k), sort_keys=True)
            for k in ("photo", "decoded_source", "loaded_sha256")
        )
        return identity + (json.dumps(saved.get("recipe"), sort_keys=True),)

    hdr_edits = {edits(v) for v in hdr_versions} - {None}
    if hdr_edits & ({edits(v) for v in sdr_versions} - {None}):
        return True, f"uses {sdr.name}: the same edits as {src.name}, saved twice."
    versions = history["versions"]

    def newest(ids: set) -> str:
        return _when(max((versions.get(v) or {} for v in ids), key=lambda v: v.get("created", 0)))

    return no(
        f"{sdr.name} was exported from the edits of {newest(sdr_versions)} "
        f"and {src.name} from those of {newest(hdr_versions)}: they are "
        f"different pictures. Export both again together."
    )'''),
]
v2 = final
for new, old in e6:
    assert v2.count(new) == 1, new[:60]
    v2 = v2.replace(new, old)
for crlf in (False, True):
    data = (v2.replace('\n', '\r\n') if crlf else v2).encode('utf-8')
    print('ecb4d84b reconstruction', 'crlf' if crlf else 'lf', hashlib.sha256(data).hexdigest()[:8])
pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\build_photos-ecb4d84b.py').write_text(v2, encoding='utf-8', newline='')
