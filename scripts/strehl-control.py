#!/usr/bin/env python3
"""Launch and control Strehl through its existing one-shot local mailbox client."""

import argparse
import json
import math
import os
import signal
from pathlib import Path
import subprocess
import sys
import time

MAX_PUBLICATION_BYTES = 4096
MAX_REPLY_BYTES = 8 * 1024 * 1024
SCREENSHOT_TIMEOUT_SECONDS = 70
# A traced screenshot (U63) plays its input script first; the desktop allows 240 s.
TRACED_SCREENSHOT_TIMEOUT_SECONDS = 250


class ControlError(Exception):
    pass


def emit(value):
    # ASCII escaping also keeps this usable in legacy Windows console encodings.
    print(json.dumps(value, ensure_ascii=True, separators=(",", ":")), flush=True)


def publication(path):
    with path.open("rb") as stream:
        content = stream.read(MAX_PUBLICATION_BYTES + 1)
    if len(content) > MAX_PUBLICATION_BYTES:
        raise ControlError("Session publication exceeds 4096 bytes")
    value = json.loads(content)
    if not isinstance(value, dict) or type(value.get("schema")) is not int or value["schema"] != 1:
        raise ControlError("Expected a schema-1 Strehl session publication")
    pid = value.get("pid")
    session = value.get("session")
    if type(pid) is not int or pid <= 0 or not isinstance(session, str):
        raise ControlError("Session publication lacks a valid PID or session path")
    descriptor = Path(session)
    if not descriptor.is_absolute() or descriptor.name != "session.json":
        raise ControlError("Publication must name an absolute session.json path")
    return value


def subprocess_options():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def invoke(args, session, *, request_path=None, request_bytes=None):
    command = [str(args.exe), "--control", "--session", session]
    options = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE,
               "timeout": args.timeout, **subprocess_options()}
    if request_bytes is not None:
        command += ["--request", "-"]
        options["input"] = request_bytes
    elif request_path is not None:
        command += ["--request", request_path]
        options["stdin"] = sys.stdin.buffer if request_path == "-" else subprocess.DEVNULL
    else:
        options["stdin"] = subprocess.DEVNULL
    try:
        result = subprocess.run(command, **options)
    except subprocess.TimeoutExpired as error:
        raise ControlError(
            "Control client timed out; the command may have been accepted. "
            "Read a snapshot before reconsidering a mutation; it was not retried."
        ) from error
    if not result.stdout:
        detail = result.stderr.decode("utf-8", errors="replace").strip()[:2048]
        error = detail or f"Control client returned no reply (exit {result.returncode})"
        return {"data": {}, "error": error}, result.returncode if result.returncode in (1, 2) else 1
    if len(result.stdout) > MAX_REPLY_BYTES + 1:
        raise ControlError("Control reply exceeds the fixed 8 MiB limit")
    try:
        reply = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise ControlError("Control client did not return exactly one JSON AgentReply") from error
    if not isinstance(reply, dict) or "data" not in reply:
        raise ControlError("Control client did not return an AgentReply object")
    if result.returncode not in (0, 1, 2):
        raise ControlError(f"Control client failed with exit {result.returncode}")
    return reply, result.returncode or int(reply.get("error") is not None)


def launch(args):
    pointer = args.session_file
    if pointer.exists():
        raise ControlError("Session publication already exists; select a fresh --session-file path")
    if not pointer.parent.is_dir():
        raise ControlError("Create the --session-file parent directory before launching")
    log_path = pointer.with_name(pointer.name + ".log")
    command = [str(args.exe), "--agent" if args.gui else "--headless",
               "--agent-session-out", str(pointer)]
    for option, value in (("--source", args.source), ("--open-run", args.open_run),
                          ("--output-dir", args.output_dir),
                          ("--catalog", args.catalog or pointer.with_suffix(".projects.json"))):
        if value is not None:
            command += [option, str(value.resolve())]
    for grant in args.grant:
        command += ["--agent-grant", str(grant.resolve())]
    if args.capture:
        command.append("--capture")
    if args.capture_settings is not None:
        command += ["--capture-settings", str(args.capture_settings.resolve(strict=True))]
    options = subprocess_options()
    if os.name != "nt":
        options["start_new_session"] = True
    with log_path.open("ab") as log:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, **options)
    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        status = process.poll()
        if status is not None:
            raise ControlError(f"Strehl exited with status {status}; inspect {log_path}")
        try:
            info = publication(pointer)
        except (FileNotFoundError, ValueError, UnicodeError):
            # Publication creation and its bounded JSON write are separate steps.
            time.sleep(0.05)
            continue
        if info["pid"] != process.pid:
            raise ControlError(
                f"Publication belongs to a different process; launched PID {process.pid} "
                f"was left running. Inspect {log_path}"
            )
        emit({"data": {"state": "session_published", "pid": process.pid,
                       "session_file": str(pointer), "session": info["session"],
                       "build": info.get("build"), "headless": not args.gui,
                       "log_file": str(log_path)}})
        if args.wait:
            status = process.wait()
            emit({"data": {"state": "process_exited", "pid": process.pid,
                           "exit_code": status}})
            return 0 if status == 0 else 1
        return 0
    raise ControlError(
        f"Publication timed out; launched PID {process.pid} was left running. "
        f"Inspect {log_path} and {pointer} before launching again"
    )




def terminate_owned_tree(process, log):
    """Escalate only the still-owned Popen child/group, then reap its parent."""
    errors = []
    tree_command_succeeded = False
    method = "taskkill /T /F" if os.name == "nt" else "killpg SIGKILL"
    try:
        if os.name == "nt":
            taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            result = subprocess.run(
                [taskkill, "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                timeout=10, **subprocess_options())
            if result.returncode != 0:
                raise ControlError(f"taskkill exited with {result.returncode}")
        else:
            # screenshot() starts this exact child in a new session, so its PID
            # also identifies the process group owned by this helper.
            os.killpg(process.pid, signal.SIGKILL)
        tree_command_succeeded = True
    except (OSError, subprocess.TimeoutExpired, ControlError) as error:
        errors.append(f"Process-tree cleanup failed: {error}")
        try:
            if process.poll() is None:
                process.kill()
        except OSError as fallback:
            errors.append(f"Fallback parent kill failed: {fallback}")
    parent_reaped = False
    try:
        process.communicate(timeout=10)
        parent_reaped = True
    except (OSError, subprocess.TimeoutExpired) as error:
        errors.append(f"Owned parent was not reaped: {error}")
    cleanup = {"method": method, "pid": process.pid,
               "tree_cleanup": "succeeded" if tree_command_succeeded and parent_reaped else "unconfirmed",
               "parent_reaped": parent_reaped, "parent_exit_code": process.returncode,
               "errors": errors}
    log.write((json.dumps({"event": "offscreen_cleanup", **cleanup}) + "\n").encode("utf-8"))
    log.flush()
    return cleanup


def screenshot(args):
    png = args.png.resolve()
    if png.exists():
        raise ControlError("Screenshot already exists; choose a fresh --png path")
    if not png.parent.is_dir():
        raise ControlError("Create the --png parent directory before rendering")
    if args.source is None and args.open_run is None and not args.capture and args.route is None:
        raise ControlError("Name what to render: --source, --open-run, --capture or --route")
    target = args.source or args.open_run
    target = target.resolve(strict=True) if target is not None else None
    if target is not None and not target.is_dir():
        raise ControlError("--source/--open-run must name a directory")
    if args.open_run is not None and args.catalog is None:
        raise ControlError("--open-run requires the isolated catalog containing that saved run")
    if args.metadata and args.source is None:
        raise ControlError("--metadata requires --source")
    if args.diagnostic_map is not None and args.open_run is None:
        raise ControlError("--diagnostic-map requires --open-run")
    if (args.diagnostic_opacity is not None or args.diagnostic_sample is not None) and args.diagnostic_map is None:
        raise ControlError("--diagnostic-opacity/sample requires --diagnostic-map")
    if (args.input_script is None) != (args.frame_trace is None):
        raise ControlError("--input-script and --frame-trace go together")
    if args.frame_trace is not None and args.frame_trace.exists():
        raise ControlError("Frame trace already exists; choose a fresh --frame-trace path")
    timeout = SCREENSHOT_TIMEOUT_SECONDS if args.frame_trace is None else TRACED_SCREENSHOT_TIMEOUT_SECONDS
    log_path = png.with_name(png.name + ".log")
    catalog = (args.catalog or png.with_suffix(".projects.json")).resolve()
    command = [str(args.exe), "--offscreen-screenshot", str(png), "--catalog", str(catalog)]
    if target is not None:
        command += ["--source" if args.source is not None else "--open-run", str(target)]
    if args.capture:
        command.append("--capture")
    if args.capture_settings is not None:
        command += ["--capture-settings", str(args.capture_settings.resolve(strict=True))]
    for option,value in (("--diagnostic-map",args.diagnostic_map),("--diagnostic-opacity",args.diagnostic_opacity),
                         ("--diagnostic-sample",args.diagnostic_sample),("--photo-zoom",args.photo_zoom),("--photo-center",args.photo_center),
                         ("--photo-scale",args.photo_scale)):
        if value is not None:
            command += [option,str(value)]
    if args.metadata:
        command.append("--metadata")
    if args.clear_to_ground:
        command.append("--clear-to-ground")
    if args.crop_tool is not None:
        command += ["--crop-tool", args.crop_tool]
    for flag, enabled in (("--edit", args.edit), ("--export", args.export), ("--projects", args.projects)):
        if enabled:
            command.append(flag)
    if args.route is not None:
        command += ["--route", args.route]
    for option, value in (("--overlay", args.overlay), ("--capture-fixture", args.capture_fixture),
                          ("--plane-hold", args.plane_hold)):
        if value is not None:
            command += [option, str(value)]
    if args.theme is not None:
        command += ["--theme", args.theme]
    if args.output_dir is not None:
        command += ["--output-dir", str(args.output_dir.resolve())]
    if args.size is not None:
        command += ["--size", args.size]
    if args.agent_session_out is not None:
        command += ["--agent", "--agent-session-out", str(args.agent_session_out.resolve())]
    if args.frame_trace is not None:
        command += ["--input-script", str(args.input_script.resolve(strict=True)),
                    "--frame-trace", str(args.frame_trace.resolve())]
    details = {"png": str(png), "log_file": str(log_path)}
    with log_path.open("ab") as log:
        log.write((json.dumps({"event": "offscreen_launch", "command": command}) + "\n").encode("utf-8"))
        log.flush()
        options = subprocess_options()
        if os.name != "nt":
            options["start_new_session"] = True
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, **options)
        details["pid"] = process.pid
        try:
            process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            log.write((json.dumps({"event": "offscreen_timeout", "timeout_seconds": timeout}) + "\n").encode("utf-8"))
            cleanup = terminate_owned_tree(process, log)
            suffix = ("Owned process-tree termination succeeded and the parent was reaped."
                      if cleanup["tree_cleanup"] == "succeeded"
                      else "Descendant cleanup is unconfirmed; inspect the cleanup log before continuing.")
            emit({"data": {**details, "state": "timed_out", "exit_code": process.returncode,
                            "cleanup": cleanup},
                  "error": f"Offscreen process exceeded {timeout} seconds. {suffix} It was not retried."})
            return 1
        status = process.returncode
        log.write((json.dumps({"event": "offscreen_exit", "exit_code": status}) + "\n").encode("utf-8"))
    details["exit_code"] = status
    if status != 0:
        emit({"data": {**details, "state": "failed"},
              "error": f"Offscreen rendering failed with exit {status}; inspect the log"})
        return status if status in (1, 2) else 1
    try:
        with png.open("rb") as image:
            header = image.read(24)
            image.seek(-12, os.SEEK_END)
            ending = image.read(12)
        if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
                or header[8:16] != b"\x00\x00\x00\x0dIHDR"
                or ending != b"\x00\x00\x00\x00IEND\xae\x42\x60\x82"):
            raise ControlError("Output is missing a PNG header or complete IEND chunk")
        dimensions = [int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")]
        if min(dimensions) <= 0:
            raise ControlError("Output PNG has invalid dimensions")
    except (OSError, ControlError) as error:
        emit({"data": {**details, "state": "invalid_output"}, "error": str(error)})
        return 1
    emit({"data": {**details, "state": "screenshot_saved", "size": dimensions,
                   "byte_length": png.stat().st_size}})
    return 0


ROUTES = ("library", "subject", "capture", "stack", "engine", "develop", "export", "rig-log")


def route_name(value):
    name = value.split(":", 1)[0]
    if name not in ROUTES or (":" in value and name != "subject"):
        raise argparse.ArgumentTypeError(
            "use library, subject[:NAME or ID], capture, stack, engine, develop, export or rig-log")
    return value


def capture_fixture(value):
    name, _, variant = value.partition("+")
    if name not in ("plan", "flight", "glance") or not all(c.isalnum() or c == "-" for c in variant):
        raise argparse.ArgumentTypeError("use plan, flight or glance, optionally with +variant")
    return value


def positive_timeout(value):
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= 300:
        raise argparse.ArgumentTypeError("timeout must be greater than 0 and at most 300 seconds")
    return seconds


# Capture's controls (lane ctl), and the Export station's batch: each helper
# command is one revision-bound request for the operation the button runs,
# sent once, as `shutdown` is.
CAPTURE_OPERATIONS = {
    "cancel-stillness-probe": "cancel_stillness_probe",
    "cancel-lamp-check": "cancel_lamp_check",
    "use-exposure-rule": "use_exposure_rule",
    # The Export station's "Export N files": the ticked presets, one batch.
    "export-ticked": "export_ticked_presets",
}
HOLD_ACTIONS = ("enable", "earlier", "test", "release-now", "retry", "dismiss", "tick",
                "define", "remove", "use-settle", "release-standing", "release-lost")


def on_off(value):
    if value not in ("on", "off"):
        raise argparse.ArgumentTypeError("use on or off")
    return value == "on"


def hold_button(args):
    """The `capture_hold` button for the helper's arguments; refuses a missing field."""
    action = args.action.replace("-", "_")
    button = {"action": action}
    needs = {"enable": ("name", "enabled"), "tick": ("name", "ticked"), "use_settle": ("name", "settle_s"),
             "define": ("hold",), "release_standing": ()}.get(action, ("name",))
    for field in needs:
        value = getattr(args, field)
        if value is None:
            raise ControlError(f"hold {args.action} needs --{field.replace('_', '-')}")
        if field == "hold":
            with open(value, "rb") as stream:
                value = json.loads(stream.read(65536))
        button[field] = value
    if action == "define" and args.previous is not None:
        button["previous"] = args.previous
    return button
HOLD_MEASURE_OPERATIONS = {
    "open": "hold_measure_open",
    "start": "hold_measure_start",
    "done": "hold_measure_done",
    "stop": "hold_measure_stop",
    "close": "hold_measure_close",
}


def revision_bound(args, info, command):
    """Take one fresh snapshot, then send `command` once at its revision; never retried."""
    reply, status = invoke(args, info["session"])
    if status != 0:
        return reply, status
    data = reply.get("data")
    revision = data.get("revision") if isinstance(data, dict) else None
    if type(revision) is not int or revision < 0:
        raise ControlError(f"Snapshot lacks a valid workspace revision; {command['operation']} was not sent")
    request = {"expected_revision": revision, "command": command}
    return invoke(args, info["session"], request_bytes=json.dumps(request).encode("utf-8"))


def plan_view(args, info):
    """Read `capture.plan_view` (the Capture step's words) from one snapshot."""
    reply, status = invoke(args, info["session"])
    if status != 0:
        return reply, status
    data = reply.get("data") if isinstance(reply.get("data"), dict) else {}
    capture = (data.get("result") or {}).get("capture") or {}
    return {"data": {"revision": data.get("revision"), "plan_view": capture.get("plan_view")}}, 0


def hold_measure_state(args, info):
    """Read `capture.tools.hold_measure` and why Measure is not offered, from one snapshot."""
    reply, status = invoke(args, info["session"])
    if status != 0:
        return reply, status
    data = reply.get("data") if isinstance(reply.get("data"), dict) else {}
    tools = ((data.get("result") or {}).get("capture") or {}).get("tools") or {}
    return {"data": {"revision": data.get("revision"), "hold_measure": tools.get("hold_measure"),
                     "refused": tools.get("hold_measure_refused")}}, 0


def step_offer_state(args, info):
    """Read `capture.tools.step_offer` and the Depth step's line, from one snapshot."""
    reply, status = invoke(args, info["session"])
    if status != 0:
        return reply, status
    data = reply.get("data") if isinstance(reply.get("data"), dict) else {}
    capture = (data.get("result") or {}).get("capture") or {}
    return {"data": {"revision": data.get("revision"),
                     "step_offer": (capture.get("tools") or {}).get("step_offer"),
                     "line": (capture.get("plan_view") or {}).get("step_offer")}}, 0


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--exe", required=True, type=Path, help="packaged Strehl executable")
    result.add_argument("--session-file", type=Path,
                        help="required except for screenshot: public --agent-session-out pointer, not session.json")
    result.add_argument("--timeout", type=positive_timeout, default=30,
                        help="bounded launch/control wait in seconds (default: 30)")
    commands = result.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("screenshot", help="render the real workspace offscreen and wait up to 70 seconds")
    capture_target = capture.add_mutually_exclusive_group()
    capture_target.add_argument("--source", type=Path, help="source directory to import")
    capture_target.add_argument("--open-run", type=Path, help="completed run already present in --catalog")
    capture_target.add_argument("--capture", action="store_true", help="native Capture tab; no source import")
    capture.add_argument("--capture-settings", type=Path, help="local native Capture settings JSON")
    capture.add_argument("--diagnostic-map", help="exact saved_diagnostics.available label from a current snapshot")
    capture.add_argument("--diagnostic-opacity", type=float, help="overlay opacity from 0 to 1")
    capture.add_argument("--diagnostic-sample", metavar="X,Y", help="normalized photograph coordinate for exact value and tile curves")
    capture.add_argument("--photo-zoom", type=float, help="linked photograph zoom, 1 to 8")
    capture.add_argument("--photo-center", metavar="X,Y", help="normalized photograph center")
    capture.add_argument("--photo-scale", type=float,
                         help="Develop/Export: screen pixels per photograph pixel, 0.01 to 64 (1 is 100 %%)")
    capture.add_argument("--clear-to-ground", action="store_true",
                         help="Develop: the Heal tool in its Clear to ground mode, cleared dust dots ruled")
    capture.add_argument("--crop-tool", metavar="STATE",
                         help="Develop: crop and straighten out: open, head, other-head (that end of the "
                              "outline turned up) or turning=DEG (as while the photograph is turned)")
    capture.add_argument("--png", required=True, type=Path, help="fresh PNG output path")
    capture.add_argument("--agent-session-out", type=Path,
                         help="publish a session here, so that commands can be sent while an input script plays")
    capture.add_argument("--metadata", action="store_true", help="open the native camera metadata panel")
    capture.add_argument("--output-dir", type=Path, help="generated results and metadata reports")
    capture.add_argument("--catalog", type=Path, help="isolated catalog (default: PNG path with .projects.json)")
    capture.add_argument("--size", metavar="WxH", help="canvas dimensions, for example 1440x940")
    capture.add_argument("--route", type=route_name,
                         help="Studio 2 station to open: library, subject[:NAME or ID], capture, stack, "
                              "engine (the Stack station's engine room), develop or export")
    capture.add_argument("--overlay", choices=["projects", "activity", "agent", "palette", "preferences",
                                                "develop-key-area", "develop-key-marks", "develop-lasso",
                                                "develop-steps"],
                         help="open a drawer, the command palette or Preferences over the station; or Develop's "
                              "Backdrop tool on a key area (develop-key-marks: with Clipping on), its lasso, or its Versions "
                              "tab with the steps of the history (develop-steps)")
    capture.add_argument("--capture-fixture", type=capture_fixture,
                         help="draw Capture from a fabricated state (plan, flight or glance, with an "
                              "optional +variant such as plan+rig or flight+warming); no camera host is reached")
    capture.add_argument("--plane-hold", type=int, metavar="N",
                         help="hold plane N (from 1) on the Stack station")
    capture.add_argument("--input-script", type=Path,
                         help="U63: play this scrub/zoom/pan script once ready (with --frame-trace)")
    capture.add_argument("--frame-trace", type=Path,
                         help="U63: fresh JSON path for per-frame stage times (see check-smoothness.py)")
    capture.add_argument("--theme", choices=["graphite", "instrument", "lightbox"],
                         help="theme for this render only; the owner's Preferences are not changed")
    pane = capture.add_mutually_exclusive_group()
    pane.add_argument("--edit", action="store_true", help="open the Develop pane (legacy flag; prefer --route develop)")
    pane.add_argument("--export", action="store_true", help="open the Export pane (legacy flag; prefer --route export)")
    pane.add_argument("--projects", action="store_true", help="open the Library pane (legacy flag; prefer --route library)")
    start = commands.add_parser("launch", help="start headless and wait for session publication")
    start.add_argument("--source", type=Path, help="source directory to import")
    start.add_argument("--open-run", type=Path, help="completed run already present in --catalog")
    start.add_argument("--capture", action="store_true", help="open native Capture")
    start.add_argument("--capture-settings", type=Path, help="local native Capture settings JSON")
    start.add_argument("--grant", action="append", type=Path, default=[],
                       help="explicitly share a directory; repeat for separate roots")
    start.add_argument("--output-dir", type=Path, help="generated results and metadata reports")
    start.add_argument("--catalog", type=Path, help="separate headless projects catalog")
    start.add_argument("--gui", action="store_true", help="explicitly open a native window instead")
    start.add_argument("--wait", action="store_true",
                       help="flush publication JSON, then stay attached until the owned process exits")
    commands.add_parser("snapshot", aliases=["status"], help="read one complete workspace snapshot")
    call = commands.add_parser("call", help="send exactly one supplied AgentRequest")
    call.add_argument("--request", required=True, help="JSON request file, or '-' for stdin")
    commands.add_parser("shutdown", aliases=["stop"],
                        help="snapshot once, then request idle headless shutdown once")
    commands.add_parser("cancel-stillness-probe",
                        help="snapshot once, then press the stillness probe's Cancel once")
    commands.add_parser("cancel-lamp-check",
                        help="snapshot once, then press the lamp check's Cancel once")
    commands.add_parser("use-exposure-rule",
                        help="snapshot once, then press the exposure rule's By capture time once")
    commands.add_parser("export-ticked",
                        help="snapshot once, then press the Export station's Export N files once")
    lamp = commands.add_parser("set-lamp-setting",
                               help="snapshot once, then set the rig settings' lamp rows once")
    lamp.add_argument("--check-in-calibration", type=on_off, help="on or off")
    lamp.add_argument("--rung-rule", type=on_off, help="on or off")
    lamp.add_argument("--ripple-hz", type=float, help="100 or 120 (twice the mains frequency)")
    commands.add_parser("plan-view", help="read capture.plan_view: the Capture step's words; changes nothing")
    offer = commands.add_parser(
        "step-offer", help="the measured step: read it, turn the option on or off, or answer the line once")
    offer.add_argument("action", choices=["state", "on", "off", "use", "keep"],
                       help="state reads capture.tools.step_offer and the line; on and off set the "
                            "option; use and keep press Use step N or Keep mine; each after one snapshot")
    hold = commands.add_parser("hold", help="snapshot once, then press one of a hold's buttons once")
    hold.add_argument("action", choices=HOLD_ACTIONS)
    hold.add_argument("--name", help="the hold, as the host lists it")
    hold.add_argument("--enabled", type=on_off, help="enable: on or off")
    hold.add_argument("--ticked", type=on_off, help="tick: on or off")
    hold.add_argument("--settle-s", dest="settle_s", type=int, help="use-settle: the settle the measure offered")
    hold.add_argument("--hold", help="define: a JSON file with the form's fields (name, route ask or outlet, ...)")
    hold.add_argument("--previous", help="define: the name of the hold made here being changed")
    measure = commands.add_parser(
        "hold-measure", help="'Measure this hold': read its state, or press one of its buttons once")
    measure.add_argument("action", choices=["state", *HOLD_MEASURE_OPERATIONS],
                         help="state reads capture.tools.hold_measure; open NAME, start, done, stop "
                              "and close each press that button once after one snapshot")
    measure.add_argument("name", nargs="?", help="the hold to measure (open only), as the host lists it")
    return result


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    if args.command != "screenshot" and args.session_file is None:
        cli.error("--session-file is required for this command")
    if args.command == "hold-measure" and (args.name is not None) != (args.action == "open"):
        cli.error("hold-measure open needs the hold's NAME; the other actions take none")
    try:
        args.exe = args.exe.resolve(strict=True)
        if not args.exe.is_file():
            raise ControlError("--exe must name a file")
        if args.command == "screenshot":
            return screenshot(args)
        args.session_file = args.session_file.resolve()
        if args.command == "launch":
            return launch(args)
        info = publication(args.session_file)
        if args.command == "call":
            reply, status = invoke(args, info["session"], request_path=args.request)
        elif args.command == "plan-view":
            reply, status = plan_view(args, info)
        elif args.command == "step-offer" and args.action == "state":
            reply, status = step_offer_state(args, info)
        elif args.command == "step-offer" and args.action in ("on", "off"):
            reply, status = revision_bound(
                args, info, {"operation": "set_step_offer", "enabled": args.action == "on"})
        elif args.command == "step-offer":
            reply, status = revision_bound(args, info, {"operation": "step_offer", "answer": args.action})
        elif args.command == "set-lamp-setting":
            command = {"operation": "set_lamp_setting"}
            for field in ("check_in_calibration", "rung_rule", "ripple_hz"):
                if getattr(args, field) is not None:
                    command[field] = getattr(args, field)
            reply, status = revision_bound(args, info, command)
        elif args.command == "hold":
            reply, status = revision_bound(args, info, {"operation": "capture_hold", "button": hold_button(args)})
        elif args.command in CAPTURE_OPERATIONS:
            reply, status = revision_bound(args, info, {"operation": CAPTURE_OPERATIONS[args.command]})
        elif args.command == "hold-measure" and args.action == "state":
            reply, status = hold_measure_state(args, info)
        elif args.command == "hold-measure":
            command = {"operation": HOLD_MEASURE_OPERATIONS[args.action]}
            if args.action == "open":
                command["name"] = args.name
            reply, status = revision_bound(args, info, command)
        else:
            reply, status = invoke(args, info["session"])
            if args.command in ("shutdown", "stop") and status == 0:
                data = reply.get("data")
                revision = data.get("revision") if isinstance(data, dict) else None
                if type(revision) is not int or revision < 0:
                    raise ControlError("Snapshot lacks a valid workspace revision; shutdown was not sent")
                request = {"expected_revision": revision, "command": {"operation": "shutdown"}}
                reply, status = invoke(args, info["session"], request_bytes=json.dumps(request).encode("utf-8"))
        emit(reply)
        return status
    except (ControlError, OSError, ValueError, UnicodeError) as error:
        emit({"data": {}, "error": str(error)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
