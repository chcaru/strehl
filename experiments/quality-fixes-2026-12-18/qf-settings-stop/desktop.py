"""Drive headless desktops, every folder of theirs scratch.

    python -B desktop.py start-line                 print the exact start line, start nothing
    python -B desktop.py cases <desktop> <room>     the four cases, with a screenshot each
    python -B desktop.py same <base> <head> <room>  readable settings: the same bytes from both
"""
import ctypes
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np
import tifffile

ROOT = pathlib.Path(__file__).resolve().parents[3]
CONTROL = ROOT / "scripts/strehl-control.py"
HIDE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def environment(room):
    home = room / "home"
    home.mkdir(parents=True, exist_ok=True)
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(("STREHL_", "RAYON_"))}
    names = ("LOCALAPPDATA", "APPDATA", "USERPROFILE", "HOME", "TEMP", "TMP", "STREHL_CACHE_DIR")
    return e | {k: str(home) for k in names}


def start_line(exe, room, tag, photo):
    own = room / tag
    return [str(exe), "--headless", "--agent-session-out", str(own / "session.json"),
            "--catalog", str(own / "projects.json"), "--capture-settings", str(own / "capture.json"),
            "--preview", str(photo), "--edit", "--output-dir", str(own / "out")]


def own_folder(room, tag):
    own = room / tag
    (own / "out").mkdir(parents=True)
    (own / "capture.json").write_text("{}", "utf-8")
    return own


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def made(folder, settings=None):
    folder.mkdir(parents=True)
    source = (ROOT / "crates/strehl-edit/src/image.rs").read_text("utf-8")
    says = source.split('LINEAR_MASTER_DESCRIPTION: &str = "')[1].split('"')[0]
    y, x = np.mgrid[0:600, 0:900].astype(np.float32)
    body = np.clip(1 - np.hypot((x - 450) / 300, (y - 300) / 190), 0, 1) ** .5 * (.75 + .25 * np.sin(x / 5) * np.sin(y / 7))
    light = np.stack([.55 * body, .32 * body, .10 * body], 2) + .004
    placed = json.dumps({"black": 0.0, "white": 1.0, "contrast": 0.0, "exposure_gain": 1.0})
    photo = folder / "master.tiff"
    tifffile.imwrite(photo, light.astype("<f4"), photometric="rgb", metadata=None,
                     description=f"{says}\nDisplayBaseline: {placed}")
    if settings is not None:
        photo.with_name("master.strehl-edits.json").write_bytes(settings)
    return photo


class Hold:
    """Another program's handle that shares nothing."""

    def __init__(self, path):
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = ctypes.c_void_p
        k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                  ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        self.handle = k.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)
        assert self.handle not in (None, ctypes.c_void_p(-1).value), ctypes.get_last_error()
        self.close_handle = k.CloseHandle
        self.close_handle.argtypes = [ctypes.c_void_p]

    def close(self):
        self.close_handle(self.handle)


class Desktop:
    def __init__(self, exe, room, tag, photo):
        self.exe, self.room, self.revision = exe, room, 0
        self.own = own_folder(room, tag)
        self.session = self.own / "session.json"
        self.log = open(self.own / "desktop.log", "wb")
        self.run = subprocess.Popen(start_line(exe, room, tag, photo), env=environment(room),
                                    stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log, creationflags=HIDE)
        print(f"   started {tag}: process {self.run.pid}", flush=True)
        for _ in range(300):
            if self.session.exists() or self.run.poll() is not None:
                break
            time.sleep(.1)
        try:
            self.state = self.settled()
        except Exception:
            self.end()
            raise

    def ask(self, *what, text=None):
        run = subprocess.run([sys.executable, "-B", CONTROL, "--exe", self.exe, "--session-file", self.session, *what],
                             env=environment(self.room), capture_output=True, text=True, encoding="utf-8", input=text,
                             creationflags=HIDE)
        try:
            return json.loads(run.stdout.splitlines()[-1])
        except (ValueError, IndexError):
            return {"error": (run.stdout + run.stderr)[-600:]}

    def settled(self):
        got = {}
        for _ in range(120):
            if self.run.poll() is not None:
                raise RuntimeError(f"the desktop ended by itself, exit {self.run.returncode}")
            got = self.ask("snapshot")
            now = (got.get("data") or {}).get("result") or {}
            if now.get("photo_ready") and not any(now["busy"].values()):
                self.revision = got["data"]["revision"]
                return now
            time.sleep(.5)
        raise RuntimeError(f"the photograph did not open: {json.dumps(got)[:600]}")

    def do(self, **command):
        self.state = self.settled()
        got = self.ask("call", "--request", "-", text=json.dumps({"expected_revision": self.revision, "command": command}))
        self.state = self.settled()
        return got.get("error") or "done"

    def end(self):
        """Ask it to close; if it will not, end this process, which this script started."""
        refused = None
        for _ in range(30):
            if self.run.poll() is not None:
                break
            refused = self.ask("shutdown").get("error")
            if not refused:
                break
            time.sleep(1)
        try:
            code = self.run.wait(30)
            print(f"   ended process {self.run.pid}: closed when asked, exit {code}", flush=True)
        except subprocess.TimeoutExpired:
            self.run.kill()
            print(f"   ended process {self.run.pid}: by its own id, it did not close ({refused})", flush=True)
        self.log.close()


def sliders(**some):
    names = ("exposure", "contrast", "highlights", "shadows", "whites", "blacks", "vibrance", "saturation", "temperature", "tint")
    return dict.fromkeys(names, 0.0) | some


def settings(**extra):
    return json.dumps({"version": 1, "global": sliders(exposure=0.5, contrast=20.0)} | extra, indent=2).encode()


def picture(exe, room, tag, photo, route, png):
    own = own_folder(room, tag)
    opener = own / "open.cmd"
    opener.write_text(f'@"{exe}" --preview "{photo}" %*\n', "utf-8")
    run = subprocess.run([sys.executable, "-B", CONTROL, "--exe", opener, "screenshot", "--catalog", own / "projects.json",
                          "--capture-settings", own / "capture.json", "--output-dir", own / "out", "--route", route,
                          "--edit" if route == "develop" else "--export", "--size", "1680x1050", "--png", png],
                         env=environment(room), capture_output=True, text=True, encoding="utf-8", creationflags=HIDE)
    print(f"   picture {png.name}: exit {run.returncode}", "" if png.exists() else (run.stdout + run.stderr)[-500:], flush=True)


def cases(exe, room):
    whole = settings()
    files = {"newer": settings(version=2), "damaged": whole[:len(whole) // 2],
             "over-limit": whole + b" " * (2 * 1024 * 1024), "locked": whole}
    for name, content in files.items():
        print(f"\n{name}")
        photo = made(room / f"photo-{name}", content)
        edits = photo.with_name("master.strehl-edits.json")
        before = sha(edits)
        hold = Hold(edits) if name == "locked" else None
        picture(exe, room, f"{name}-picture", photo, "develop", room / f"{name}.png")
        if name == "newer":
            picture(exe, room, "newer-export-picture", photo, "export", room / "newer-export.png")
        desktop = Desktop(exe, room, name, photo)
        try:
            print("   it says:", desktop.state.get("settings_unread"))
            print("   an export:", desktop.do(operation="export", file_name="one", format="png", color_space="srgb", hdr=False))
            print("   contrast 10:", desktop.do(operation="set_adjustments", adjustments=sliders(contrast=10.0)))
            time.sleep(2)
        finally:
            if hold:
                hold.close()
            desktop.end()
        written = [p.name for p in room.rglob("*.png") if p.parent != room]
        print("   exported:", written or "nothing", "| the settings file:", "every byte as before" if sha(edits) == before else "CHANGED")


def same(base, head, room):
    results = {}
    for tag, exe in (("base", base), ("head", head)):
        print(f"\n{tag}: {sha(exe)[:12]}")
        photo = made(room / tag / "photo", settings())
        edits = photo.with_name("master.strehl-edits.json")
        desktop = Desktop(exe, room, f"{tag}-desktop", photo)
        try:
            print("   exposure 1.25:", desktop.do(operation="set_adjustments", adjustments=sliders(exposure=1.25, contrast=20.0)))
            time.sleep(2)
            for kind in ("png", "jpeg", "tiff", "avif"):
                print(f"   {kind}:", desktop.do(operation="export", file_name="same", format=kind, color_space="srgb", hdr=False))
                time.sleep(1)
                desktop.settled()
        finally:
            desktop.end()
        found = {p.suffix: p for p in room.rglob("same.*") if (room / f"{tag}-desktop") in p.parents or photo.parent in p.parents}
        results[tag] = found | {"settings": edits}
    print()
    for kind in sorted(results["base"], key=str):
        a, b = (results[t].get(kind) for t in ("base", "head"))
        if b is None:
            print(kind, "is missing from head")
            continue
        x, y = a.read_bytes(), b.read_bytes()
        off = [i for i in range(min(len(x), len(y))) if x[i] != y[i]] if x != y else []
        detail = "" if x == y else f": sizes {len(x)} and {len(y)}, {len(off)} bytes differ, from {off[0] if off else '-'} to {off[-1] if off else '-'}"
        print(kind, "THE SAME BYTES" if x == y else "DIFFERENT" + detail, sha(a)[:12], sha(b)[:12])


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "start-line":
        room = pathlib.Path("<room>")
        print(subprocess.list2cmdline(start_line("strehl-ui.exe", room, "<tag>", room / "photo" / "master.tiff")))
    elif what == "cases":
        cases(pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]).resolve())
    elif what == "same":
        same(*(pathlib.Path(a).resolve() for a in sys.argv[2:5]))
