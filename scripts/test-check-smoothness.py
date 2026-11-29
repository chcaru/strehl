"""Controls for the U63 smoothness harness: statistics, attribution and the gate."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "check_smoothness", Path(__file__).with_name("check-smoothness.py"))
harness = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(harness)

SCRIPT = {"schema": 1, "settle_ms": 100, "phases": [
    {"name": "scrub", "kind": "scrub", "steps": 40},
    {"name": "pan", "kind": "pan", "steps": 40},
]}


def record(frame, phase, begin, *, events=1, wait=2.0, poll=0.5, update=4.0, tess=0.5,
           upload=0.5, acquire=1.0, submit=0.5, present=0.2, scanout=None, window=True):
    """One frame with the stated stage durations (ms)."""
    r = {"frame": frame, "phase": phase, "events": events,
         "input_ms": begin - wait if events else None, "last_input_ms": begin - wait if events else None,
         "begin_ms": begin, "poll_ms": poll, "present_count": None, "scanout_ms": None,
         "textures": 0, "texture_bytes": 0}
    r["update_end_ms"] = t = begin + poll + update
    r["paint_start_ms"] = t = t + tess
    r["uploaded_ms"] = t = t + upload
    if window:
        r["acquired_ms"] = t = t + acquire
        r["submitted_ms"] = t = t + submit
        r["presented_ms"] = t = t + present
        r["gpu_done_ms"] = None
        if scanout is not None:
            r["scanout_ms"] = t + scanout
    else:
        r["acquired_ms"] = None
        r["submitted_ms"] = t = t + submit
        r["presented_ms"] = None
        r["gpu_done_ms"] = t + present
    return r


def trace(update_ms=4.0, window=True, spike=None, missing=0, scanout=None):
    records, frame, t = [], 100, 0.0
    for phase in (0, 1):
        for i in range(40):
            update = spike if spike is not None and i == 20 else update_ms
            records.append(record(frame, phase, t, update=update, window=window, scanout=scanout))
            frame += 1
            t += 16.7
    # A drain frame after the last phase is not counted.
    records.append(record(frame, None, t, events=0, window=window))
    phases = [{"name": p["name"], "kind": p["kind"], "target": "scrub" if p["kind"] == "scrub" else "photo",
               "start_ms": 0, "end_ms": 0, "scheduled": 40, "injected": 40 - (missing if i == 0 else 0),
               "missing_target": missing if i == 0 else 0} for i, p in enumerate(SCRIPT["phases"])]
    return {"schema": 1, "mode": "window" if window else "offscreen",
            "frame_out": "presented_ms" if window else "gpu_done_ms", "build": "test",
            "delay_ms": 0, "script": SCRIPT, "phases": phases, "records": records}


def result(t, size="1680x1050"):
    return {"schema": 1, "receipt": {"size": size}, "summary": harness.summarize(t)}


class Statistics(unittest.TestCase):
    def test_nearest_rank_percentiles(self):
        values = list(range(1, 101))
        self.assertEqual(harness.percentile(values, 0.50), 50)
        self.assertEqual(harness.percentile(values, 0.95), 95)
        self.assertEqual(harness.percentile(values, 0.99), 99)
        self.assertEqual(harness.percentile([7.0], 0.99), 7.0)
        self.assertIsNone(harness.percentile([], 0.5))
        s = harness.stats([10.0, 20.0, 40.0, None, float("nan")])
        self.assertEqual((s["n"], s["max_ms"], s["over_16_7ms"], s["over_33ms"]), (3, 40.0, 2, 1))

    def test_latency_frame_time_and_stages_per_phase(self):
        summary = harness.summarize(trace())
        scrub = summary["phases"][0]
        # wait 2 + poll .5 + update 4 + tess .5 + upload .5 + acquire 1 + submit .5 + present .2
        self.assertAlmostEqual(scrub["latency"]["p50_ms"], 9.2, places=6)
        self.assertAlmostEqual(scrub["frame_time"]["p99_ms"], 7.2, places=6)
        self.assertEqual(scrub["latency"]["n"], 40, "the drain frame is excluded")
        self.assertAlmostEqual(scrub["interval"]["p50_ms"], 16.7, places=6)
        self.assertEqual(scrub["interval"]["n"], 39)
        self.assertAlmostEqual(scrub["stages"]["update"]["p50_ms"], 4.0, places=6)
        self.assertAlmostEqual(scrub["stages"]["acquire"]["p50_ms"], 1.0, places=6)
        self.assertNotIn("gpu", scrub["stages"])
        self.assertTrue(scrub["valid"])
        self.assertEqual(scrub["latency_scanout"]["coverage"], 0.0)

    def test_offscreen_frame_out_is_gpu_completion(self):
        summary = harness.summarize(trace(window=False))
        pan = summary["phases"][1]
        self.assertEqual(summary["frame_out"], "gpu_done_ms")
        self.assertIn("gpu", pan["stages"])
        self.assertNotIn("acquire", pan["stages"])
        self.assertAlmostEqual(pan["latency"]["p50_ms"], 2 + 0.5 + 4 + 0.5 + 0.5 + 0.5 + 0.2, places=6)

    def test_scanout_is_reported_when_dxgi_gives_it(self):
        pan = harness.summarize(trace(scanout=12.0))["phases"][1]
        self.assertEqual(pan["latency_scanout"]["coverage"], 1.0)
        self.assertAlmostEqual(pan["latency_scanout"]["p50_ms"], 9.2 + 12.0, places=6)
        self.assertAlmostEqual(pan["stages"]["scanout"]["p50_ms"], 12.0, places=6)

    def test_a_spike_is_charged_to_its_longest_stage(self):
        scrub = harness.summarize(trace(spike=40.0))["phases"][0]
        self.assertEqual(scrub["spikes"]["count"], 1)
        self.assertEqual(scrub["spikes"]["by_stage"], {"update": 1})
        self.assertEqual(scrub["spikes"]["worst"][0]["stage"], "update")
        self.assertEqual(scrub["frame_time"]["over_33ms"], 1)

    def test_a_phase_that_missed_its_target_is_invalid(self):
        scrub = harness.summarize(trace(missing=3))["phases"][0]
        self.assertFalse(scrub["valid"])
        self.assertIn("no scrub target", scrub["problems"][0])


class Gate(unittest.TestCase):
    def test_identical_runs_pass(self):
        status, lines = harness.compare(result(trace()), result(trace()), 0.10, 1.0)
        self.assertEqual(status, 0)
        self.assertTrue(lines and all(line.startswith("ok") for line in lines))

    def test_a_per_frame_delay_fails_the_gate(self):
        # The input made to fail: every frame's update 10 ms longer, as
        # STREHL_FRAME_TRACE_DELAY_MS=10 does in the desktop.
        status, lines = harness.compare(result(trace()), result(trace(update_ms=14.0)), 0.10, 1.0)
        self.assertEqual(status, 1)
        self.assertTrue(any(line.startswith("REGRESSED") and "latency" in line for line in lines))

    def test_a_change_within_tolerance_passes(self):
        status, _ = harness.compare(result(trace()), result(trace(update_ms=4.5)), 0.10, 1.0)
        self.assertEqual(status, 0)

    def test_an_improvement_passes_and_only_p95_p99_are_gated(self):
        status, lines = harness.compare(result(trace(update_ms=8.0)), result(trace()), 0.10, 1.0)
        self.assertEqual(status, 0)
        self.assertTrue(all((" p95 " in line) or (" p99 " in line) for line in lines))

    def test_scanout_is_gated_only_with_coverage_on_both_sides(self):
        _, without = harness.compare(result(trace()), result(trace(scanout=12.0)), 0.10, 1.0)
        self.assertFalse(any("latency_scanout" in line for line in without))
        status, lines = harness.compare(result(trace(scanout=12.0)), result(trace(scanout=30.0)), 0.10, 1.0)
        self.assertEqual(status, 1)
        self.assertTrue(any(line.startswith("REGRESSED") and "latency_scanout" in line for line in lines))

    def test_incomparable_results_are_refused(self):
        base = result(trace())
        for new in (result(trace(window=False)), result(trace(missing=2)), result(trace(), size="1280x800")):
            with self.subTest():
                status, lines = harness.compare(base, new, 0.10, 1.0)
                self.assertEqual(status, 2)
                self.assertTrue(lines[0].startswith("NOT COMPARABLE"))
        other = copy.deepcopy(trace())
        other["script"] = {**SCRIPT, "settle_ms": 200}
        self.assertEqual(harness.compare(base, result(other), 0.10, 1.0)[0], 2)

    def test_the_command_line_gate_exits_1_on_regression(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            base, new = Path(folder, "a.json"), Path(folder, "b.json")
            base.write_text(json.dumps(result(trace())), encoding="utf-8")
            new.write_text(json.dumps(result(trace(update_ms=30.0))), encoding="utf-8")
            self.assertEqual(harness.main(["compare", str(base), str(new)]), 1)
            self.assertEqual(harness.main(["compare", str(base), str(base)]), 0)


if __name__ == "__main__":
    unittest.main()
