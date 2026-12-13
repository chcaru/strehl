//! Lane gate-windows (review, fifth pass): the engine opens its own binary
//! as it starts, before anything else, and the windows-first caches' key
//! (the binary's SHA-256) is later read through that handle, so a process
//! whose file is replaced on disk while it runs still keys its caches on the
//! code it runs (the handle's reading is tested in `pixel_shift_cmd`). Its
//! own test binary: the handle is opened once per process, and here nothing
//! but `run_from` opens it.

#[test]
fn the_engine_opens_its_binary_at_start() {
    assert!(!strehl_cli::build_identity_pinned());
    // A command that reads no cache and fails at once (its folder does not
    // exist): only the engine's start can have opened the binary.
    let missing = std::env::temp_dir().join("gw-build-identity-no-such-capture");
    // SAFETY: the process entry's contract; this test binary runs this one
    // test, and nothing else runs here.
    let run = unsafe {
        strehl_cli::run_from([
            "strehl".into(),
            "run-report".into(),
            missing.into_os_string(),
        ])
    };
    assert!(run.is_err(), "the folder does not exist");
    assert!(strehl_cli::build_identity_pinned());
}
