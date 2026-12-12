//! Lane gate-windows (review, fifth pass): under windows-first the engine
//! reads its build identity (the SHA-256 of its executable, the key of the
//! windows-first caches) as it starts, before anything else, so a process
//! whose file is replaced on disk while it runs still keys its caches on the
//! code it runs. Its own test binary: the identity is read once per process,
//! and here nothing but `run_from` reads it.

#[test]
fn the_engine_reads_its_build_identity_at_start_under_windows_first() {
    assert!(!strehl_cli::build_identity_read());
    // SAFETY: this test binary runs this one test, on this thread, before
    // anything reads the environment.
    unsafe { std::env::set_var("STREHL_PIXEL_SHIFT_OFFSETS", "windows-first") };
    // A command that reads no cache and fails at once (its folder does not
    // exist): only the engine's start can have read the identity.
    let missing = std::env::temp_dir().join("gw-build-identity-no-such-capture");
    // SAFETY: the process entry's contract; nothing else runs here.
    let run = unsafe {
        strehl_cli::run_from([
            "strehl".into(),
            "run-report".into(),
            missing.into_os_string(),
        ])
    };
    assert!(run.is_err(), "the folder does not exist");
    assert!(strehl_cli::build_identity_read());
}
