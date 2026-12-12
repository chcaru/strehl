//! Lane gate-windows, the flip: `STREHL_PIXEL_SHIFT_OFFSETS` unset is
//! windows-first, `witness` is the off value, and windows-first is in force
//! only on a render that assembles four-shot groups, so a single-shot render
//! is as before whatever the switch. Its own test binary: it sets the
//! process environment, which nothing else here reads.

use strehl_cli::pixel_shift_cmd::{OffsetsMode, windows_first_in_force};

fn set(key: &str, value: Option<&str>) {
    // SAFETY: this test binary runs this one test, on this thread.
    unsafe {
        match value {
            Some(v) => std::env::set_var(key, v),
            None => std::env::remove_var(key),
        }
    }
}

#[test]
fn windows_first_is_the_default_on_four_shot_renders_only() {
    let cases = [
        // (STREHL_PIXEL_SHIFT, STREHL_PIXEL_SHIFT_OFFSETS, mode, in force)
        (None, None, OffsetsMode::WindowsFirst, false),
        (Some("remosaic"), None, OffsetsMode::WindowsFirst, true),
        (Some("remosaic"), Some(""), OffsetsMode::WindowsFirst, true),
        (
            Some("remosaic-ungated"),
            None,
            OffsetsMode::WindowsFirst,
            true,
        ),
        (
            Some("remosaic"),
            Some("windows-first"),
            OffsetsMode::WindowsFirst,
            true,
        ),
        (
            Some("remosaic"),
            Some("witness"),
            OffsetsMode::Witness,
            false,
        ),
        (
            Some("remosaic"),
            Some("windows"),
            OffsetsMode::Windows,
            false,
        ),
        (Some("off"), None, OffsetsMode::WindowsFirst, false),
        (Some("member1"), None, OffsetsMode::WindowsFirst, false),
        (
            None,
            Some("windows-first"),
            OffsetsMode::WindowsFirst,
            false,
        ),
    ];
    for (shift, offsets, mode, in_force) in cases {
        set("STREHL_PIXEL_SHIFT", shift);
        set("STREHL_PIXEL_SHIFT_OFFSETS", offsets);
        assert_eq!(
            OffsetsMode::from_env().unwrap(),
            mode,
            "{shift:?} {offsets:?}"
        );
        assert_eq!(
            windows_first_in_force().unwrap(),
            in_force,
            "{shift:?} {offsets:?}"
        );
    }
    set("STREHL_PIXEL_SHIFT", Some("remosaic"));
    set("STREHL_PIXEL_SHIFT_OFFSETS", Some("first"));
    assert!(
        windows_first_in_force().is_err(),
        "an unknown value is refused"
    );
}
