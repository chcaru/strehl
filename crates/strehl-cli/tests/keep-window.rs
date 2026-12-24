//! `strehl stack --keep-window` where no window could be kept: refused before a
//! frame is looked for. The stack named here does not exist, so a run that went
//! on would end with another message.

use std::process::Command;

fn said(more: &[&str]) -> String {
    let nowhere = std::env::temp_dir().join("strehl-no-such-stack");
    let mut run = Command::new(env!("CARGO_BIN_EXE_strehl"));
    for (name, _) in std::env::vars_os() {
        if name.to_string_lossy().starts_with("STREHL_") {
            run.env_remove(name);
        }
    }
    run.arg("stack").arg(&nowhere).args(["--out", "o.tiff"]);
    run.args(["--keep-window", "0,0,800,800", "--window-store", "store"]);
    let done = run.args(more).output().unwrap();
    assert!(!done.status.success());
    String::from_utf8_lossy(&done.stderr).into_owned()
}

#[test]
fn the_estimator_keeps_no_window() {
    let said = said(&["--merge", "estimator"]);
    let what = "--keep-window belongs to the pyramid merge";
    assert!(said.contains(what), "{said}");
}

#[test]
fn a_region_only_repair_keeps_no_window() {
    let said = said(&[
        "--srgb",
        "--linear-master",
        "l.tiff",
        "--region-recipe",
        "r.json",
        "--region-only-master",
        "m.tiff",
        "--region-only-photo",
        "p.tiff",
    ]);
    assert!(said.contains("cannot be used with"), "{said}");
    assert!(said.contains("--region-only-master"), "{said}");
}
