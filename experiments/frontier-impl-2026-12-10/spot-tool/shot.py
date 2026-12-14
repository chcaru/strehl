"""One offscreen screenshot of Develop on runs/a with a chosen sidecar, under the GPU lock (lane spot-tool).

usage: python -I shot.py EXE SIDECAR.json WORK PNG [extra screenshot arguments...]
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import desk  # noqa: E402

LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")
RUN = Path(r"C:\strehl-scratch\impl\spot-tool\runs\a")


def main():
    exe, sidecar, work, png = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3]).resolve(), \
        Path(sys.argv[4]).resolve()
    extra = sys.argv[5:]
    shutil.copyfile(sidecar, RUN / "result.strehl-edits.json")
    work.mkdir(parents=True)
    (work / "state").mkdir()
    desk.make_catalog(RUN, work / "catalog.json")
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
        (LOCK / "owner.txt").write_text(f"spot-tool {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
        command = [sys.executable, "-I", str(desk.HELPER), "--exe", str(exe), "screenshot", "--open-run", str(RUN),
                   "--catalog", str(work / "catalog.json"), "--capture-settings", str(settings),
                   "--output-dir", str(work), "--route", "develop", "--png", str(png), *extra]
        done = subprocess.run(command, capture_output=True, text=True, env=desk.env_for(work))
        print("exit", done.returncode)
        print(done.stdout[-2000:], done.stderr[-2000:])
    finally:
        (LOCK / "owner.txt").unlink(missing_ok=True)
        LOCK.rmdir()


if __name__ == "__main__":
    main()
