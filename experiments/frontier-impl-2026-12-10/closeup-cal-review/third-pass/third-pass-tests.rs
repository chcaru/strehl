//! Review of lane closeup-cal, third pass (acd54dfe8): which runs `size_sample`
//! takes, and what the clamp does. Included only while the review runs (a
//! `#[path]` module in `capture-station.rs`, never committed there).
use super::super::plan;
use super::*;
use crate::capture_client::{ShutterStored, StoredRaws, size_sample};
use serde_json::json;

/// A run folder as the host and receiver write it: `kind`, `n` RAWs at
/// `isos` in turn (four a group), receipts in name order, `finished` with a
/// `result.json`, `pair` false: one receipt's original size off by one.
fn run(
    dir: &std::path::Path,
    name: &str,
    kind: &str,
    n: usize,
    isos: &[u64],
    finished: bool,
    pair: bool,
) -> std::path::PathBuf {
    let d = dir.join(name);
    std::fs::create_dir_all(&d).unwrap();
    std::fs::write(
        d.join("manifest.json"),
        json!({"capture_kind":kind,"initial_status":{"model":"ILCE-7CR"},"raw_format":"sony-uncompressed"})
            .to_string(),
    )
    .unwrap();
    if finished {
        std::fs::write(d.join("result.json"), "{}").unwrap();
    }
    let mut rec = String::new();
    let mut ev = String::from("{\"event\":\"created\"}\n");
    for g in 0..n.div_ceil(4) {
        let files: Vec<_> = (0..4.min(n - g * 4))
            .map(|m| json!({"bytes": 125_000_000 + g * 4 + m}))
            .collect();
        let iso = isos[g % isos.len()];
        ev.push_str(
            &json!({"event":"capture_buffered","data":{"exposure":{"iso":iso,"shutter":1_638_410},
                "response":{"camera_reply":{"files":files}}}})
            .to_string(),
        );
        ev.push('\n');
    }
    for k in 0..n {
        let bytes = 125_000_000 + k + usize::from(!pair && k == 3);
        rec.push_str(
            &json!({"logical_name":format!("frame-{:06}.ARW", k + 1),"ok":true,"bytes":bytes,
                "storage_bytes":38_000_000 + k,"storage_encoding":"strehl-archive-v2"})
            .to_string(),
        );
        rec.push('\n');
    }
    std::fs::write(d.join("events.jsonl"), ev).unwrap();
    std::fs::write(d.join("transfer-receipts.jsonl"), rec).unwrap();
    d
}

#[test]
fn third_pass_which_runs_are_samples() {
    let dir = tempfile::tempdir().unwrap();
    let p = dir.path();
    let cases = [
        ("plan stack", run(p, "a", "plan", 64, &[100], true, true)),
        ("proof plane (test run)", run(p, "b", "test", 8, &[100], true, true)),
        ("survey", run(p, "c", "survey", 40, &[100], true, true)),
        ("test shot", run(p, "d", "test", 1, &[100], true, true)),
        ("aperture arm (positions)", run(p, "e", "positions", 9, &[100], true, true)),
        ("in flight", run(p, "f", "plan", 64, &[100], false, true)),
        ("two ISOs", run(p, "g", "plan", 64, &[100, 800], true, true)),
        ("7 RAWs", run(p, "h", "plan", 7, &[100], true, true)),
        ("not paired", run(p, "i", "plan", 64, &[100], true, false)),
        ("ISO 800 stack", run(p, "j", "plan", 64, &[800], true, true)),
        ("stopped early, 8 RAWs, result written", run(p, "k", "plan", 8, &[100], true, true)),
    ];
    for (what, d) in cases {
        let got = size_sample(&d).map(|(iso, by)| (iso, by.iter().map(|s| s.raws).sum::<usize>()));
        eprintln!("sample: {what}: {got:?}");
    }
    // A run with no manifest kind (an older host): refused.
    let old = run(p, "l", "plan", 64, &[100], true, true);
    std::fs::write(
        old.join("manifest.json"),
        json!({"initial_status":{"model":"ILCE-7CR"}}).to_string(),
    )
    .unwrap();
    eprintln!("sample: no capture_kind: {:?}", size_sample(&old).map(|r| r.0));
}

/// D: a sample that prices above the host's bound is shown at the bound, and
/// a host that reports no bound leaves it unclamped.
#[test]
fn third_pass_the_clamp_is_silent() {
    let sample = StoredRaws {
        folder: "s".into(),
        model: "ILCE-7CR".into(),
        raw_format: "sony-uncompressed".into(),
        raws: 64,
        original: 125_000_000,
        stored: 60_000_000,
        encoding: "strehl-archive-v2".into(),
        by_shutter: Some(vec![ShutterStored {
            shutter: 1_638_410,
            raws: 64,
            stored: 60_000_000,
        }]),
        iso: Some(100),
    };
    for frame in [None, Some(20_000_000u64)] {
        let mut s = Snapshot {
            online: true,
            observed: Some(Instant::now()),
            receiver: json!({"ok":true,"compress_raw":true,"archive_format":2,"free_bytes":56_000_000_000u64}),
            samples: vec![sample.clone()],
            ..Default::default()
        };
        let mut state = json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready",
            "connected":true,"busy":false,"editable":true,"position":1000,"camera_model":"ILCE-7CR",
            "plan":{"start":1000,"end":1170,"step":17,"settle_ms":500,"approach":128,"capture_timeout_s":120},
            "start_set":true,"end_set":true,"planned":11,"shots_per_plane":4,"raw_max_bytes":167_772_160u64,
            "exposure":{"iso":100,"shutter":1_638_410,"iso_options":[100],"shutter_options":[1_638_410],
                "writable":true,"mode":"M","problem":null}});
        if let Some(f) = frame {
            state["storage_frame_bytes"] = json!(f);
        }
        s.set_state(state);
        let e = plan::expected_stack_bytes(&s, 11, Some(1_638_410));
        let b = plan::host_bound(&s, 44);
        eprintln!("clamp: frame bound {frame:?}: expected {e:?}, host bound {b:?}, unclamped {}", 44 * 60_000_000u64);
    }
}
