"""Rollback check (lane spot-tool, round 2): dots made by this branch, then the packaged candidate 7 opens,
exports and edits the same photograph, then this branch opens it again.

usage: python -I oldbuild.py NEW_EXE OLD_EXE WORK

Every instance is headless with scratch LOCALAPPDATA, catalog, output folder and a dead-end capture
settings file (desk.py), on the scratch copy runs/a. Prints what each step found; writes WORK/report.json.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import desk  # noqa: E402

RUN = HERE / "runs" / "a"
EDITS = RUN / "result.strehl-edits.json"
SPOTS = RUN / "result.strehl-ground-spots.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


class Session:
    def __init__(self, exe, work):
        self.exe, self.work = exe, work
        work.mkdir(parents=True)
        (work / "state").mkdir()
        (work / "out").mkdir()
        desk.make_catalog(RUN, work / "catalog.json")
        settings = work / "capture.json"
        settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                        "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                            encoding="utf-8")
        code, out, err = desk.ctl(exe, work, "launch", "--open-run", str(RUN), "--catalog",
                                  str(work / "catalog.json"), "--output-dir", str(work / "out"),
                                  "--capture-settings", str(settings), timeout=120)
        assert code == 0, (code, out, err)
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 180
        while not self.snapshot().get("photo_ready"):
            assert time.monotonic() < deadline, "photograph never ready"
            time.sleep(1.0)

    def snapshot(self):
        code, out, err = desk.ctl(self.exe, self.work, "snapshot")
        assert code == 0, (code, err)
        data = json.loads(out)["data"]
        self.revision = data["revision"]
        return data["result"]

    def call(self, command):
        self.snapshot()
        code, reply = desk.call(self.exe, self.work, {"expected_revision": self.revision, "command": command})
        return code, reply

    def export(self, name):
        code, reply = self.call({"operation": "export", "file_name": name, "format": "tiff",
                                 "color_space": "srgb", "hdr": False})
        assert code == 0, reply
        deadline = time.monotonic() + 240
        while True:
            found = [p for p in (RUN / (name + ".tiff"), *(self.work / "out").rglob(name + ".tiff")) if p.exists()]
            if found and self.snapshot().get("export_capabilities", {}).get("busy") is not True:
                time.sleep(2.0)
                return found[0]
            assert time.monotonic() < deadline, "export never appeared"
            time.sleep(2.0)

    def close(self):
        time.sleep(3.0)
        code, out, err = desk.ctl(self.exe, self.work, "shutdown", timeout=60)
        for _ in range(60):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        return f"shutdown exit {code}; process {self.pid} STILL RUNNING"


def centres():
    spots = json.loads((HERE / "ground-spots-a.json").read_text(encoding="utf-8"))["ground_spots"]
    out = []
    for s in spots:
        ys = [s["origin"][1] + r[0] for r in s["lit"]]
        x0 = min(s["origin"][0] + r[1] for r in s["lit"])
        x1 = max(s["origin"][0] + r[2] for r in s["lit"])
        out.append([((x0 + x1) / 2) / 9504, ((min(ys) + max(ys) + 1) / 2) / 6336])
    return out


def main():
    new, old, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    work.mkdir(parents=True)
    shutil.copyfile(HERE / "sidecar-a-owner.json", EDITS)
    SPOTS.unlink(missing_ok=True)
    report = {}

    # 1. This branch: a crop and the 17 dots.
    s = Session(new, work / "n1")
    recipe = s.snapshot()["development"]
    recipe["crop"] = {"min": [0.05, 0.05], "max": [0.95, 0.95]}
    code, reply = s.call({"operation": "set_develop", "recipe": recipe})
    print("n1 crop", code, json.dumps(reply)[:160])
    results = []
    for uv in centres():
        code, reply = s.call({"operation": "clear_ground_spot", "at": uv, "reach_px": 4})
        results.append(reply.get("data", {}).get("result", {}).get("result"))
    snap = s.snapshot()
    report["n1"] = {"clicks": results, "ground_spots": snap.get("ground_spots"), "close": s.close()}
    report["n1"]["edits_sha"], report["n1"]["spots_sha"] = sha(EDITS), sha(SPOTS)
    shutil.copyfile(EDITS, work / "edits-n1.json")
    if SPOTS.exists():
        shutil.copyfile(SPOTS, work / "spots-n1.json")
    print("n1", json.dumps(report["n1"])[:600])

    # 2. The packaged candidate 7: open, export, one edit.
    s = Session(old, work / "o1")
    snap = s.snapshot()
    saved = json.loads((work / "edits-n1.json").read_text(encoding="utf-8"))
    report["o1"] = {"development_equals_saved_edits": snap["development"] == saved,
                    "warnings": snap.get("warnings") or snap.get("edit_warnings"),
                    "crop": snap["development"].get("crop"), "backdrop": snap["development"].get("backdrop")}
    exported = s.export("old-build")
    shutil.move(str(exported), work / "export-o1.tiff")
    recipe = snap["development"]
    recipe["global"]["exposure"] = round(recipe["global"]["exposure"] + 0.25, 2)
    code, reply = s.call({"operation": "set_develop", "recipe": recipe})
    report["o1"]["edit"] = [code, json.dumps(reply)[:160]]
    report["o1"]["close"] = s.close()
    report["o1"]["edits_sha"], report["o1"]["spots_sha"] = sha(EDITS), sha(SPOTS)
    shutil.copyfile(EDITS, work / "edits-o1.json")
    print("o1", json.dumps(report["o1"])[:800])

    # 3. This branch again.
    s = Session(new, work / "n2")
    snap = s.snapshot()
    after_old = json.loads((work / "edits-o1.json").read_text(encoding="utf-8"))
    report["n2"] = {"ground_spots": snap.get("ground_spots"),
                    "development_equals_old_builds_edits": snap["development"] == after_old,
                    "exposure": snap["development"]["global"]["exposure"],
                    "crop": snap["development"].get("crop")}
    exported = s.export("new-build")
    shutil.move(str(exported), work / "export-n2.tiff")
    report["n2"]["close"] = s.close()
    report["n2"]["edits_sha"], report["n2"]["spots_sha"] = sha(EDITS), sha(SPOTS)
    print("n2", json.dumps(report["n2"])[:800])
    (work / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    shutil.copyfile(HERE / "sidecar-a-owner.json", EDITS)
    SPOTS.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
