"""Review of lane avif-exif: the site's photo pipeline, as it stands at monorepo 7b211ee2, on a pair of
Strehl exports (one HDR, one SDR from one desktop batch), entirely in scratch.

  python -I site.py SITE_WORKTREE OUT ALBUM HDR.avif SDR.avif

SITE_WORKTREE: a detached worktree of the monorepo at 7b211ee2 (scratch). OUT: a fresh scratch folder.
build_photos.py is imported unmodified from the worktree with PHOTOS_STAGING_DIR=OUT\\staging; only its
in-memory ALBUMS list is replaced by one album holding the two files (the owner's album configuration
is not read or changed), and its main() is run for that album, so it writes the scratch worktree's
app/src/data/photos.json and OUT\\staging. Then build_travel_assets.py runs unmodified as a program with
ALBUM --hdr-only --source OUT\\staging --output OUT\\hdr. Neither script uploads (upload_r2.py is not
run); every variable whose name holds R2, AWS, CLOUDFLARE or RCLONE is removed first.
"""
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

site, out, album = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
hdr, sdr = Path(sys.argv[4]).resolve(), Path(sys.argv[5]).resolve()
out.mkdir()
for k in list(os.environ):
    if any(w in k.upper() for w in ("R2", "AWS", "CLOUDFLARE", "RCLONE")):
        del os.environ[k]
os.environ["PHOTOS_STAGING_DIR"] = str(out / "staging")
assert str(site).lower().startswith("c:\\strehl-scratch\\"), site
report = {"site": str(site), "album": album, "hdr": str(hdr), "sdr": str(sdr)}
sys.path.insert(0, str(site / "tools" / "photos"))
import build_photos as bp  # noqa: E402

assert str(bp.STAGING_DIR).lower().startswith("c:\\strehl-scratch\\"), bp.STAGING_DIR
assert str(bp.MANIFEST_PATH).lower().startswith("c:\\strehl-scratch\\"), bp.MANIFEST_PATH
bp.ALBUMS = [bp.Album(album, files={"hdr": hdr, "sdr": sdr})]
sys.argv = ["build_photos.py", album, "--force"]
try:
    bp.main()
    report["build_photos"] = "ok"
except BaseException as err:  # noqa: BLE001
    report["build_photos"] = f"{type(err).__name__}: {err}"
    report["traceback"] = traceback.format_exc()[-1500:]
manifest = json.loads(bp.MANIFEST_PATH.read_text(encoding="utf-8"))
mine = next((a for a in manifest["albums"] if a["id"] == album), None)
report["manifest_album"] = mine and [{k: p.get(k) for k in ("id", "w", "h", "hdr", "sizes", "original", "exif",
                                                             "takenAt")} for p in mine["photos"]]
if report["build_photos"] == "ok":
    env = dict(os.environ)
    done = subprocess.run([sys.executable, str(site / "tools" / "photos" / "build_travel_assets.py"), album,
                           "--hdr-only", "--source", str(out / "staging"), "--output", str(out / "hdr"),
                           "--workers", "2"], capture_output=True, text=True, env=env)
    report["build_travel_assets"] = {"exit": done.returncode, "stdout": done.stdout[-800:],
                                     "stderr": done.stderr[-1500:]}
    manifest = json.loads(bp.MANIFEST_PATH.read_text(encoding="utf-8"))
    mine = next(a for a in manifest["albums"] if a["id"] == album)
    report["hdr_sizes"] = {p["id"]: p.get("hdrSizes") for p in mine["photos"]}
report["files"] = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
(out / "site-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
print(json.dumps(report, indent=1)[:6000])
