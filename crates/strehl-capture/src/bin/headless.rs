use anyhow::{Context, Result};
use clap::Parser;
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{
    net::SocketAddr,
    path::PathBuf,
    sync::{Arc, Mutex},
};
use strehl_capture::{
    hold::{self, Holds, HoldsConfig},
    lan::Lan,
    power::{PowerConfig, RigPower},
    remote::WebServer,
    schedule,
    session::{Controls, Session},
    transfer::{PcCamera, TransferConfig},
    worker::Worker,
};

#[derive(Parser)]
#[command(about = "Strehl Capture headless LAN service")]
struct Args {
    #[arg(long)]
    config: PathBuf,
    /// Preview/controls simulator only; never opens a camera or transfers a RAW.
    #[arg(long)]
    demo: bool,
}
#[derive(Serialize, Deserialize)]
struct Config {
    bind: SocketAddr,
    pairing_key: String,
    bridge: PathBuf,
    journal_directory: PathBuf,
    transfer: TransferConfig,
    #[serde(default)]
    power: Option<PowerConfig>,
    /// C8: the holds' settings file (commands defined only here, read and
    /// never written by the service). Absent: `holds.json` beside this
    /// configuration file.
    #[serde(default)]
    holds: Option<PathBuf>,
}
fn main() -> Result<()> {
    // C8: the hold watchdog (a systemd timer runs it with `--once`; a
    // detached helper runs it until no hold record is left).
    if std::env::args_os()
        .nth(1)
        .is_some_and(|a| a == hold::WATCHDOG_ARG)
    {
        let rest: Vec<_> = std::env::args_os().skip(2).collect();
        std::process::exit(hold::watchdog_main(&rest));
    }
    let args = Args::parse();
    let config: Config = serde_json::from_slice(
        &std::fs::read(&args.config).context("Read headless configuration")?,
    )?;
    let report = Arc::new(Mutex::new(
        json!({"mode":"host-pc","state":"idle","message":"Lossless RAW L → PC · RAM buffer only"}),
    ));
    // C8, lane c8b: the rig's own outlets are never a hold made in the UI.
    let reserved_plugs: Vec<String> = config
        .power
        .as_ref()
        .map(|p| vec![p.light.id.clone(), p.camera.id.clone()])
        .unwrap_or_default();
    let worker = if args.demo {
        demo_worker(&config)?
    } else {
        let bridge = config.bridge;
        let transfer = config.transfer.clone();
        let report = report.clone();
        let power = config
            .power
            .map(|p| RigPower::new(p, Lan::parse(&transfer.lan)?))
            .transpose()?;
        Worker::with_power(
            Box::new(move || {
                Ok(Box::new(PcCamera::connect(
                    &bridge,
                    transfer.clone(),
                    report.clone(),
                )?))
            }),
            power,
        )
    };
    let worker = Arc::new(worker);
    // C8: the holds; the start releases whatever a previous run left held.
    let holds_file = config.holds.clone().unwrap_or_else(|| {
        args.config
            .parent()
            .map_or_else(|| PathBuf::from("holds.json"), |d| d.join("holds.json"))
    });
    let holds = Holds::start(HoldsConfig::host(
        holds_file,
        &config.transfer.state_directory,
        Some(config.transfer.lan.clone()),
    ));
    holds.reserve_plugs(reserved_plugs);
    // Camera-safe: while "manage power" is on, a record has these plugs
    // switched off if this host dies.
    if let Some(rig) = &worker.power {
        holds.manage_power_plugs(
            rig.plugs()
                .iter()
                .map(|p| hold::Plug {
                    id: p.id.clone(),
                    ip: p.ip,
                })
                .collect(),
            config.transfer.lan.clone(),
        );
    }
    worker.attach_holds(holds);
    // Camera-safe (the root's addition): "manage power" survives a restart.
    worker.keep_managed_power(config.transfer.state_directory.join("managed-power.json"));
    // The lens's ends as found, kept across restarts (2026-11-24).
    worker.keep_lens_travel(config.transfer.state_directory.join("lens-travel.json"));
    let mut session = Session::new(
        worker.clone(),
        Arc::new(Mutex::new(Controls::new(config.journal_directory))),
        args.demo,
    );
    if !args.demo {
        session.transfer = Some(report);
    }
    let default_warmup = worker.power.as_ref().map_or(5, |rig| rig.warmup_seconds());
    let store = schedule::store(
        config.transfer.state_directory.join("studio-schedule.json"),
        default_warmup,
    )?;
    if let Some(rig) = &worker.power {
        rig.set_warmup(store.lock().unwrap().warmup());
    }
    // C1: the warm-up rule and sentinel planes kept across restarts.
    worker.set_program(store.lock().unwrap().program());
    session.schedule = Some(store);
    let session = Arc::new(session);
    let server = WebServer::start_configured(
        session.clone(),
        config.bind,
        Some(config.pairing_key),
        Some(Lan::parse(&config.transfer.lan)?),
    )?;
    schedule::start_clock(&session)?;
    println!(
        "Strehl Capture listening on port {} (local network only).",
        server.port
    );
    println!("Open the saved pairing link; credentials are not written to service logs.");
    // The runtime is used only for shutdown; camera calls remain on their owner thread.
    // A clean stop: Ctrl-C, or the service stopped (SIGTERM, as `systemctl
    // stop` and the deploy send it; before the ruling of the second review
    // it ended the process at once).
    tokio::runtime::Runtime::new()?.block_on(async {
        #[cfg(unix)]
        {
            let mut term =
                tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())?;
            tokio::select! {
                r = tokio::signal::ctrl_c() => r?,
                _ = term.recv() => {}
            }
        }
        #[cfg(not(unix))]
        tokio::signal::ctrl_c().await?;
        anyhow::Ok(())
    })?;
    // Camera-safe (the ruling of the second review): with managed power on,
    // nothing running and the camera powered by this host, the camera is
    // powered off and the record released; during a capture, left as it is.
    eprintln!("Strehl Capture stopping: {}", worker.clean_stop());
    worker.request_stop();
    drop(server);
    Ok(())
}
/// The demo host's worker. Debug builds only: with a plug fixture
/// ([`strehl_capture::power::TEST_PLUG_PROXY_ENV`]), the demo rig's camera,
/// and simulated plugs when the configuration has a `power` section
/// (camera-safe checks).
#[cfg(debug_assertions)]
fn demo_worker(config: &Config) -> Result<Worker> {
    use strehl_capture::demo_rig;
    if demo_rig::enabled() {
        let (factory, usb) = demo_rig::parts();
        let rig = config
            .power
            .clone()
            .map(|p| RigPower::with_usb(p, Lan::parse(&config.transfer.lan)?, usb))
            .transpose()?;
        return Ok(Worker::with_power(factory, rig));
    }
    Ok(Worker::new(PathBuf::new(), true))
}
#[cfg(not(debug_assertions))]
fn demo_worker(_config: &Config) -> Result<Worker> {
    Ok(Worker::new(PathBuf::new(), true))
}
