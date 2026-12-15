"""Lane d6-gainmap, job 2: the desktop's one-file export, driven through the control interface, and the round trip
through the packaged older builds (candidates 10 and 7).

usage: python -I desk.py NEW_EXE C10_EXE C7_EXE WORK

Every instance is headless with a scratch LOCALAPPDATA, a scratch catalog (one record: the owner's record of the
harlequin's run, read only, remapped onto a scratch copy of that run), scratch presets, a dead-end capture
settings file and outputs in scratch. STREHL_* variables are stripped; STREHL_GAIN_MAP=on is set only where named.
Offscreen screenshots of the Export station use copies of the catalog. Writes WORK/report.json and pictures.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\d6-gainmap\scripts\strehl-control.py")
OWNER_CATALOG = Path(r"C:\Users\chris\AppData\Local\Strehl\projects.json")
OWNER_PRESETS = Path(r"C:\Users\chris\AppData\Local\Strehl\export-presets.json")
OWNER_RUN = r"C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0"
WEB = "00000000000000000000000000000001"
SAME = (("same-hdr", {"format": "avif", "hdr": True, "quality": 90, "speed": 10}),
        ("same-tiff", {"format": "tiff", "color_space": "srgb", "hdr": False}))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def plain(value):
    return value[4:] if isinstance(value, str) and value.startswith("\\\\?\\") else value


def make_catalog(run_dir, path):
    data = json.loads(OWNER_CATALOG.read_text(encoding="utf-8"))
    record = [r for r in data["runs"] if plain(r["directory"]).lower() == OWNER_RUN.lower()]
    assert len(record) == 1
    record = json.loads(json.dumps(record[0]))
    for key in ("directory", "output", "log"):
        record[key] = plain(record[key]).replace(OWNER_RUN, str(run_dir))
    catalog = {"layout": data.get("layout", {}), "runs": [record], "nodes": [], "selected": None,
               "next_node_id": 1}
    path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")


def make_presets(path):
    """The owner's presets (AVIF HDR Web), read only, without their folders or per-photograph names."""
    data = json.loads(OWNER_PRESETS.read_text(encoding="utf-8"))
    data["destinations"] = {}
    data["names"] = {}
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")


class Desk:
    def __init__(self, exe, work, run, catalog, on, label):
        self.exe, self.work, self.run, self.catalog, self.on, self.label = exe, work, run, catalog, on, label
        self.session = work / f"session-{label}"
        self.session.mkdir()

    def env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
        env["LOCALAPPDATA"] = str(self.work / "state")
        env["XDG_STATE_HOME"] = str(self.work / "state")
        if self.on:
            env["STREHL_GAIN_MAP"] = "on"
        return env

    def ctl(self, *args, timeout=60, session=True):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(self.exe)]
        if session:
            command += ["--session-file", str(self.session / "ready.json")]
        command += ["--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=self.env(), timeout=timeout + 60)
        return done.returncode, done.stdout, done.stderr

    def launch(self):
        code, out, err = self.ctl("launch", "--open-run", str(self.run), "--catalog", str(self.catalog),
                                  "--output-dir", str(self.work / "out"), "--capture-settings",
                                  str(self.work / "capture.json"), timeout=180)
        assert code == 0, (code, out, err)
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 300
        while not self.snapshot().get("photo_ready"):
            assert time.monotonic() < deadline, "photograph never ready"
            time.sleep(1.0)
        return self

    def snapshot(self):
        code, out, err = self.ctl("snapshot")
        assert code == 0, (code, err)
        data = json.loads(out)["data"]
        self.revision = data["revision"]
        return data["result"]

    def call(self, command):
        self.snapshot()
        path = self.session / "request.json"
        path.write_text(json.dumps({"expected_revision": self.revision, "command": command}), encoding="utf-8")
        code, out, err = self.ctl("call", "--request", str(path))
        try:
            reply = json.loads(out) if out.strip() else {"error": err}
        except json.JSONDecodeError:
            reply = {"raw": out, "stderr": err}
        return code, reply

    def export(self, name, **options):
        command = {"operation": "export", "file_name": name, **options}
        code, reply = self.call(command)
        if code != 0:
            return code, reply, None
        suffix = {"avif": ".avif", "tiff": ".tiff", "png": ".png", "jpeg": ".jpg"}[options["format"]]
        deadline = time.monotonic() + 600
        while True:
            found = self.run / (name + suffix)
            if found.exists() and self.snapshot().get("export_capabilities", {}).get("busy") is not True:
                time.sleep(3.0)
                return code, reply, found
            assert time.monotonic() < deadline, "export never appeared"
            time.sleep(2.0)

    def close(self):
        time.sleep(3.0)
        code, out, err = self.ctl("shutdown", timeout=60)
        for _ in range(90):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        return f"shutdown exit {code}; process {self.pid} STILL RUNNING"

    def screenshot(self, png, catalog_copy):
        shutil.copyfile(self.catalog, catalog_copy)
        code, out, err = self.ctl("screenshot", "--open-run", str(self.run), "--catalog", str(catalog_copy),
                                  "--capture-settings", str(self.work / "capture.json"), "--output-dir",
                                  str(self.work / "out"), "--route", "export", "--size", "1680x1050", "--png",
                                  str(png), timeout=300, session=False)
        return code, (out + err)[-400:]


def files(work, run):
    """Everything the round trip must keep."""
    names = ["catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"]
    out = {n: sha(work / n) for n in names}
    out["edits"] = sha(run / "result.strehl-edits.json")
    out["master"] = None  # hashed once at the start and the end (large)
    for f in sorted(run.glob("*.avif")) + sorted(run.glob("*.tiff")):
        if f.name not in ("master.tiff", "result.tiff"):
            out[f.name] = sha(f)
    return out


def catalog_exports(work):
    data = json.loads((work / "catalog.json").read_text(encoding="utf-8"))
    return [{"id": e["id"], "path": e["path"], "format": e["settings"]["format"], "hdr": e["settings"]["hdr"],
             "has_gain_map_field": "gain_map" in e["settings"]} for e in data.get("photo_exports", [])]


def main():
    new, c10, c7, work = (Path(a).resolve() for a in sys.argv[1:5])
    run = work / "run"
    report = {}
    (work / "state").mkdir(parents=True, exist_ok=True)
    (work / "out").mkdir(exist_ok=True)
    (work / "pictures").mkdir(exist_ok=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    make_catalog(run, work / "catalog.json")
    make_presets(work / "export-presets.json")
    (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": [WEB]}), encoding="utf-8")
    report["master_sha_start"] = sha(run / "master.tiff")
    report["start"] = files(work, run)

    # Screenshots of the Export station: switch off, switch on (the Web preset marked).
    for on in (False, True):
        d = Desk(new, work, run, work / "catalog.json", on, f"shot-{'on' if on else 'off'}")
        report[f"shot_{'on' if on else 'off'}"] = d.screenshot(
            work / "pictures" / f"export-station-switch-{'on' if on else 'off'}.png",
            work / f"catalog-shot-{'on' if on else 'off'}.json")
    report["after_shots"] = files(work, run)

    # n1: the new build, switch on: a one-file export and an ordinary HDR one through the control interface.
    d = Desk(new, work, run, work / "catalog.json", True, "n1").launch()
    report["n1"] = {}
    for name, opts in (("one-file", {"format": "avif", "hdr": True, "gain_map": True, "quality": 90, "speed": 10}),
                       ("hdr-only", {"format": "avif", "hdr": True, "quality": 90, "speed": 10})):
        code, reply, path = d.export(name, **opts)
        report["n1"][name] = {"exit": code, "reply": json.dumps(reply)[:400], "file": str(path) if path else None}
    report["n1"]["close"] = d.close()
    report["n1"]["exports"] = catalog_exports(work)
    report["n1"]["files"] = files(work, run)
    report["n1"]["marks"] = (work / "catalog.gain-map.json").read_text(encoding="utf-8") \
        if (work / "catalog.gain-map.json").exists() else None
    d = Desk(new, work, run, work / "catalog.json", True, "shot-n1")
    report["shot_n1"] = d.screenshot(work / "pictures" / "export-station-after-one-file-export.png",
                                     work / "catalog-shot-n1.json")

    # n0: the new build, switch off: refused, and nothing new written.
    d = Desk(new, work, run, work / "catalog.json", False, "n0").launch()
    before = files(work, run)
    code, reply, path = d.export("refused", format="avif", hdr=True, gain_map=True)
    report["n0"] = {"refused_exit": code, "reply": json.dumps(reply)[:400], "file": str(path) if path else None}
    report["n0"]["files_unchanged_by_the_refusal"] = files(work, run) == before
    # The same exports as candidate 10 makes next, before any edit: byte-identical with the switch off.
    for name, opts in SAME:
        code, reply, path = d.export(f"{name}-new", **opts)
        report["n0"][name] = [code, sha(path) if path else None]
    report["n0"]["close"] = d.close()
    report["n0"]["new_files_besides_exports"] = sorted(
        str(p.relative_to(work)) for p in work.rglob("*gain-map*"))

    # The older builds: open, edit, export, save; then the new build again.
    for label, exe in (("c10", c10), ("c7", c7)):
        d = Desk(exe, work, run, work / "catalog.json", False, label).launch()
        if label == "c10":
            for name, opts in SAME:
                code, reply, path = d.export(f"{name}-c10", **opts)
                report.setdefault("same", {})[name] = {
                    "new": report["n0"][name][1], "c10": sha(path) if path else None}
        snap = d.snapshot()
        r = {"warnings": snap.get("warnings") or snap.get("edit_warnings"),
             "load_error": snap.get("catalog_error") or snap.get("load_error")}
        recipe = snap["development"]
        recipe["global"]["exposure"] = round(recipe["global"]["exposure"] + 0.1, 2)
        code, reply = d.call({"operation": "set_develop", "recipe": recipe})
        r["edit"] = [code, json.dumps(reply)[:200]]
        code, reply, path = d.export(f"by-{label}", format="tiff", color_space="srgb", hdr=False)
        r["export"] = [code, json.dumps(reply)[:200], str(path) if path else None]
        r["close"] = d.close()
        r["exports"] = catalog_exports(work)
        r["files"] = files(work, run)
        report[label] = r

    d = Desk(new, work, run, work / "catalog.json", True, "n2").launch()
    snap = d.snapshot()
    report["n2"] = {"exposure": snap["development"]["global"]["exposure"], "close": d.close(),
                    "exports": catalog_exports(work), "files": files(work, run)}
    d = Desk(new, work, run, work / "catalog.json", True, "shot-n2")
    report["shot_n2"] = d.screenshot(work / "pictures" / "export-station-after-older-builds.png",
                                     work / "catalog-shot-n2.json")
    # A lost mark (an entry an older build re-created, simulated): the file still tells.
    marks = work / "catalog.gain-map.json"
    kept = marks.read_bytes()
    marks.unlink()
    d = Desk(new, work, run, work / "catalog.json", True, "shot-lost")
    report["shot_lost_mark"] = d.screenshot(work / "pictures" / "export-station-mark-lost-file-tells.png",
                                            work / "catalog-shot-lost.json")
    marks.write_bytes(kept)
    report["master_sha_end"] = sha(run / "master.tiff")
    (work / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=1)[:6000])


if __name__ == "__main__":
    main()
