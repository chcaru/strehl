//! The desktop's side of C8 holds without the desktop's window, for the
//! acceptance tests: polls a capture host's state and runs the holds this
//! machine defines (`<folder>/holds.json`) when the host asks, exactly as
//! the desktop does. Killing it is "killing the desktop".
//!
//! `hold-desktop-agent <controller http://ip:port> <pairing key> <folder>`
//! `hold-desktop-agent --hold-watchdog <records> [--once]` (its own helper)
use std::{path::PathBuf, time::Duration};
use strehl_capture::hold::{self, desktop};

fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.first().is_some_and(|a| a == hold::WATCHDOG_ARG) {
        std::process::exit(hold::watchdog_main(&args[1..]));
    }
    if args.len() != 3 {
        eprintln!("usage: hold-desktop-agent <controller> <key> <folder>");
        std::process::exit(2);
    }
    let controller = args[0].to_string_lossy().into_owned();
    let key = args[1].to_string_lossy().into_owned();
    let folder = PathBuf::from(&args[2]);
    let agent = desktop::Agent::start(
        desktop::AgentConfig::in_folder(&folder),
        desktop::http_poster(),
    );
    println!("agent {}", agent.status());
    let client = reqwest::blocking::Client::builder()
        .no_proxy()
        .timeout(Duration::from_secs(3))
        .build()
        .unwrap();
    loop {
        if let Ok(response) = client
            .get(format!("{controller}/api/state"))
            .bearer_auth(&key)
            .send()
            && let Ok(state) = response.json::<serde_json::Value>()
        {
            agent.observe(&state, &controller, &key);
        }
        std::thread::sleep(Duration::from_millis(500));
    }
}
