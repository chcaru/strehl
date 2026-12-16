//! Shared runtime for the standalone receiver and Strehl's background mode.
use crate::receiver::Receiver;
use anyhow::{Context, Result};
use std::{
    net::SocketAddr,
    path::{Path, PathBuf},
    thread,
    time::{Duration, Instant},
};

pub fn run(config: PathBuf) -> Result<()> {
    run_sweeping(config, None)
}

/// [`run`]; `holds`: the desktop's hold records folder (`holds` beside its
/// Capture settings). Session-hold round 2 (the root's decision 1b): the
/// receiver starts at log-on, so once it holds its port it runs the same
/// start-up sweep the desktop runs when it is opened ([`sweep_desktop_holds`]):
/// a hold left by a power cut or a release that did not get out is given back
/// at the next start of the PC without Strehl being opened. A hold whose
/// holder is alive (its lock held) is never released by it.
pub fn run_sweeping(config: PathBuf, holds: Option<PathBuf>) -> Result<()> {
    #[cfg(windows)]
    let _awake = Awake::new()?;
    tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .enable_all()
        .build()?
        .block_on(async {
            let receiver = Receiver::open(config)?;
            let listener = tokio::net::TcpListener::bind(receiver.bind())
                .await
                .context("Open receiver port")?;
            // After the port: a second receiver that cannot have it exits at
            // once and must not cut a release short.
            if let Some(dir) = holds {
                let _ = thread::Builder::new()
                    .name("receiver-hold-sweep".into())
                    .spawn(move || {
                        sweep_desktop_holds(
                            &dir,
                            Duration::from_secs(30),
                            Duration::from_secs(12 * 3600),
                        )
                    });
            }
            axum::serve(
                listener,
                receiver
                    .router()
                    .into_make_service_with_connect_info::<SocketAddr>(),
            )
            .with_graceful_shutdown(async {
                let _ = tokio::signal::ctrl_c().await;
            })
            .await?;
            Ok(())
        })
}

/// The desktop's start-up sweep of its hold records ([`crate::hold::sweep`]),
/// run by the receiver: every record whose owner is gone, or whose deadline
/// has passed, is released by its own program and token. A release that
/// fails (the appliance not reachable yet at log-on) is tried again every
/// `every` until none is left failing, for at most `limit`. Prints names and
/// outcomes only, never a program or a token. Returns the last pass.
pub fn sweep_desktop_holds(
    dir: &Path,
    every: Duration,
    limit: Duration,
) -> Vec<crate::hold::Swept> {
    let end = Instant::now() + limit;
    loop {
        let swept = crate::hold::sweep(dir);
        for s in &swept {
            eprintln!(
                "Receiver: hold sweep: {} ({}): {}",
                s.name,
                s.why,
                if s.released {
                    "released".to_owned()
                } else {
                    format!("not released: {}", s.failure.clone().unwrap_or_default())
                }
            );
        }
        if swept.iter().all(|s| s.released) || Instant::now() >= end {
            return swept;
        }
        thread::sleep(every);
    }
}

// This request belongs to the receiver process, not the editing window.
// The display may sleep. Exiting releases only this process's request.
#[cfg(windows)]
struct Awake;
#[cfg(windows)]
#[link(name = "kernel32")]
unsafe extern "system" {
    fn SetThreadExecutionState(flags: u32) -> u32;
}
#[cfg(windows)]
impl Awake {
    fn new() -> Result<Self> {
        anyhow::ensure!(
            unsafe { SetThreadExecutionState(0x80000001) } != 0,
            "Could not keep the receiver awake"
        );
        Ok(Self)
    }
}
#[cfg(windows)]
impl Drop for Awake {
    fn drop(&mut self) {
        unsafe {
            SetThreadExecutionState(0x80000000);
        }
    }
}
