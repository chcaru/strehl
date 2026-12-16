//! A hold that needs no hardware (C8 acceptance): `hold` and `release`
//! write a state file, `check` reads it. Faults are switched by files
//! beside it, so a test can change them while a capture runs.
//!
//! `hold-fixture hold <state> [ignored...]`: prints `TOKEN-SECRET-456
//! was=<previous state>` as its first line and writes `held`.
//! `hold-fixture release <state> [ignored...] <token>`: writes `released`
//! and logs the token it got as its last argument and in
//! `STREHL_HOLD_TOKEN`. `hold-fixture check <state>`: exit 0 held, 1
//! released, 2 anything else.
//!
//! Fault files: `<state>.fail-hold` (hold exits 3), `<state>.hang-hold`
//! (hold sleeps 120 s), `<state>.slow-hold` holding seconds (hold logs
//! `hold started`, sleeps that long, then holds), `<state>.fail-release`
//! holding a count (release
//! exits 4 while it is above zero, counting down; `always` never stops),
//! `<state>.slow-release` holding seconds (release logs `release started`
//! and sleeps that long first),
//! `<state>.check-lies` (check always reads released),
//! `<state>.release-noop` (release exits 0 and changes nothing),
//! `<state>.honour-tokens` (release writes the state named by its token's
//! `was=`, as a program that puts back what it found; with no token it
//! changes nothing, or with `<state>.normal` beside it writes that file's
//! state, the normal setting).
use std::{
    io::Write,
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};

fn now_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis()
}
fn beside(state: &Path, suffix: &str) -> PathBuf {
    let mut name = state.as_os_str().to_owned();
    name.push(suffix);
    PathBuf::from(name)
}
fn log(state: &Path, line: &str) {
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(beside(state, ".log"))
    {
        let _ = writeln!(f, "{} {line}", now_ms());
    }
}
fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!("usage: hold-fixture <hold|release|check> <state> [...]");
        std::process::exit(2);
    }
    let state = PathBuf::from(&args[1]);
    let current = std::fs::read_to_string(&state).unwrap_or_else(|_| "running".into());
    let current = current.trim();
    match args[0].as_str() {
        "hold" => {
            if beside(&state, ".hang-hold").exists() {
                std::thread::sleep(std::time::Duration::from_secs(120));
            }
            if let Ok(s) = std::fs::read_to_string(beside(&state, ".slow-hold")) {
                log(&state, "hold started");
                let s: u64 = s.trim().parse().unwrap_or(5);
                std::thread::sleep(std::time::Duration::from_secs(s));
            }
            if beside(&state, ".fail-hold").exists() {
                log(&state, "hold failed");
                std::process::exit(3);
            }
            std::fs::write(&state, "held").unwrap();
            log(&state, &format!("hold was={current}"));
            println!("TOKEN-SECRET-456 was={current}");
            println!("a second line that is not the token");
        }
        "release" => {
            // Session-hold round 2: `<state>.slow-release` holding seconds:
            // the release takes that long (logs `release started` first).
            if let Ok(s) = std::fs::read_to_string(beside(&state, ".slow-release")) {
                log(&state, "release started");
                let s: f64 = s.trim().parse().unwrap_or(2.0);
                std::thread::sleep(std::time::Duration::from_secs_f64(s));
            }
            let fail = beside(&state, ".fail-release");
            if let Ok(count) = std::fs::read_to_string(&fail) {
                let count = count.trim();
                if count == "always" {
                    log(&state, "release failed");
                    std::process::exit(4);
                }
                let n: u32 = count.parse().unwrap_or(0);
                if n > 0 {
                    std::fs::write(&fail, (n - 1).to_string()).unwrap();
                    log(&state, "release failed");
                    std::process::exit(4);
                }
            }
            let token = args.last().cloned().unwrap_or_default();
            let env = std::env::var("STREHL_HOLD_TOKEN").unwrap_or_default();
            if beside(&state, ".release-noop").exists() {
                // A broken release: exits 0 and switches nothing.
                log(&state, "release did nothing");
            } else if beside(&state, ".honour-tokens").exists() {
                // A "put back what I found" program: the state its hold
                // found, from the token; with no token, nothing to put back.
                match token.split_once("was=") {
                    Some((_, was)) => std::fs::write(&state, was.trim()).unwrap(),
                    // `<state>.normal`: a program that puts back its normal
                    // setting when it has no token (as holds are asked to).
                    None => match std::fs::read_to_string(beside(&state, ".normal")) {
                        Ok(normal) => {
                            std::fs::write(&state, normal.trim()).unwrap();
                            log(&state, "release without a token: normal setting put back");
                        }
                        Err(_) => log(&state, "release without a token: nothing put back"),
                    },
                }
            } else {
                std::fs::write(&state, "released").unwrap();
            }
            log(&state, &format!("release arg=[{token}] env=[{env}]"));
        }
        "check" => {
            // Seventeenth reading: every check run is counted in
            // `<state>.checks` (one line each), and `<state>.check-once`
            // makes the next check silent (30 s) and is then removed.
            {
                use std::io::Write as _;
                if let Ok(mut f) = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(beside(&state, ".checks"))
                {
                    let _ = writeln!(f, "check");
                }
            }
            if std::fs::remove_file(beside(&state, ".check-once")).is_ok() {
                std::thread::sleep(std::time::Duration::from_secs(30));
            }
            // `<state>.slow-check` holding seconds: the check takes that
            // long (a slow read-back of the appliance).
            if let Ok(s) = std::fs::read_to_string(beside(&state, ".slow-check")) {
                let s: f64 = s.trim().parse().unwrap_or(1.0);
                std::thread::sleep(std::time::Duration::from_secs_f64(s));
            }
            if beside(&state, ".check-lies").exists() {
                std::process::exit(1);
            }
            std::process::exit(match current {
                "held" => 0,
                "released" | "running" => 1,
                _ => 2,
            });
        }
        _ => std::process::exit(2),
    }
}
