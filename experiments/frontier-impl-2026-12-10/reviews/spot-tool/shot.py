"""Review of lane spot-tool: one offscreen screenshot of Develop on a scratch run with a chosen sidecar,
under the GPU lock.

usage: python -I shot.py EXE RUN_DIR SIDECAR.json WORK PNG [extra screenshot arguments...]
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import desk  # noqa: E402

LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")


def main():
    exe, run, sidecar, work, png = (Path(a).resolve() for a in sys.argv[1:6])
    extra = sys.argv[6:]
    shutil.copyfile(sidecar, run / "result.strehl-edits.json")
    work.mkdir(parents=True)
    (work / "state").mkdir()
    desk.make_catalog(run, work / "catalog.json")
    settings = work / "capture.json"
    settings.write_text('{"controller":"http://127.0.0.1:9","pairing_key":"' + "0" * 48 +
                        '","lan":"127.0.0.0/8","receiver_config":"' + str(work / "receiver.json").replace("\\", "\\\\")
                        + '"}', encoding="utf-8")
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            print("gpu lock held; waiting", flush=True)
            time.sleep(30)
    try:
        (LOCK / "owner.txt").write_text(f"review-spot {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
        command = [sys.executable, "-I", str(desk.HELPER), "--exe", str(exe), "--timeout", "120", "screenshot",
                   "--open-run", str(run), "--catalog", str(work / "catalog.json"), "--capture-settings",
                   str(settings), "--output-dir", str(work), "--route", "develop", "--png", str(png), *extra]
        done = subprocess.run(command, capture_output=True, text=True, env=desk.env_for(work))
        print("exit", done.returncode)
        print(done.stdout[-1500:], done.stderr[-1500:])
    finally:
        (LOCK / "owner.txt").unlink(missing_ok=True)
        LOCK.rmdir()


if __name__ == "__main__":
    main()
