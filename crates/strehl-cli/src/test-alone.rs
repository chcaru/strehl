//! Tests that need the process to themselves. The harness runs the tests of
//! this library as threads of one process, so what is one for the process (its
//! environment, a render's settings) is shared by all of them: a test that sets
//! such a thing changes the tests that run beside it. It runs in a process of
//! its own instead.

/// What a child is given to know itself by. Not a `STREHL_` name: those are
/// settings, and some tests refuse any that they do not know.
const ALONE: &str = "TEST_ALONE";

/// True in the process of its own; elsewhere it runs the test `name` (its whole
/// path in this library) there, and fails with it. A test returns when this is false.
pub(crate) fn alone(name: &str) -> bool {
    alone_with(name, |_| {})
}

/// [`alone`], with what `also` changes in the child: its environment.
pub(crate) fn alone_with(name: &str, also: impl FnOnce(&mut std::process::Command)) -> bool {
    if std::env::var_os(ALONE).is_some_and(|v| v == name) {
        return true;
    }
    let mut child = std::process::Command::new(std::env::current_exe().unwrap());
    child
        .args(["--exact", name, "--include-ignored", "--nocapture"])
        .env(ALONE, name);
    also(&mut child);
    let out = child.output().expect("the child runs");
    let said = String::from_utf8_lossy(&out.stdout);
    let why = String::from_utf8_lossy(&out.stderr);
    println!("{said}{why}");
    assert!(
        out.status.success() && said.contains("1 passed; 0 failed"),
        "{name} failed in its own process"
    );
    false
}

/// A private control of a research harness, which sets `variable` to a new
/// folder and pins the other settings itself: true when it is set. Without a
/// harness the test `name` runs in a process of its own, with a new folder that
/// goes when it passes and, where `pinned` is given, those settings and no other
/// `STREHL_` one.
pub(crate) fn harness_or_alone(
    name: &str,
    variable: &str,
    pinned: Option<&[(&str, &str)]>,
) -> bool {
    if std::env::var_os(variable).is_some() {
        return true;
    }
    let short = name.rsplit("::").next().unwrap_or(name);
    let root = std::env::temp_dir().join(format!("strehl-{short}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&root);
    std::fs::create_dir_all(&root).unwrap();
    println!(
        "{name}: should it fail, its folder stays: {}",
        root.display()
    );
    alone_with(name, |child| {
        if let Some(pinned) = pinned {
            for (key, _) in std::env::vars_os() {
                let upper = key.to_string_lossy().to_ascii_uppercase();
                if upper.starts_with("STREHL_") {
                    child.env_remove(key);
                }
            }
            child.envs(pinned.iter().copied());
        }
        child.env(variable, root.join("output"));
    });
    let _ = std::fs::remove_dir_all(&root);
    false
}

/// The child runs the test it is named for, and only that; a test that fails
/// there fails here, and so does a name that no test has.
#[test]
fn a_test_alone_runs_once_and_fails_with_its_child() {
    let me = "test_alone::a_test_alone_runs_once_and_fails_with_its_child";
    if std::env::var_os(ALONE).is_some_and(|v| v == me) {
        assert!(std::env::var_os("TEST_ALONE_FAILS").is_none(), "told to");
        return;
    }
    assert!(!alone(me));
    let fails = |name: &'static str| {
        std::panic::catch_unwind(|| alone_with(name, |c| drop(c.env("TEST_ALONE_FAILS", "1"))))
    };
    assert!(fails(me).is_err(), "a failing child passed");
    assert!(fails("test_alone::no_such_test").is_err(), "no test passed");
}
