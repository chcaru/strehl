//! Camera-safe (brief `camera-safe`, 2026-12-11), items 1 and 3: while
//! managed power is on, a record has the managed plugs switched off once the
//! host is gone: by the watchdog's sweep (the helper, or the timer's
//! `--once` pass) and by the next start's sweep. On the loopback plug
//! fixture; no real plug.
use super::*;
use crate::power::fixture::{CAMERA_ID, CAMERA_IP, LIGHT_ID, LIGHT_IP, Plugs};

const LAN: &str = "10.42.17.0/24";

fn config(dir: &Path) -> HoldsConfig {
    HoldsConfig {
        settings: dir.join("holds.json"),
        state: dir.join("holds-state.json"),
        records: dir.join("records"),
        lan: Some(LAN.into()),
        watchdog: Vec::new(),
        retries: 5,
        retry_every: Duration::from_millis(60),
        desktop_fresh: Duration::from_secs(15),
        timer_checks: false,
        programs: PathBuf::from(HOLD_PROGRAMS_DIR),
    }
}
fn switch(plugs: &Plugs) -> PlugSwitch {
    PlugSwitch::with_client(
        Lan::parse(LAN).unwrap(),
        Client::builder()
            .proxy(reqwest::Proxy::all(&plugs.proxy).unwrap())
            .retry(reqwest::retry::never())
            .build()
            .unwrap(),
    )
}
fn managed() -> Vec<Plug> {
    vec![
        Plug {
            id: CAMERA_ID.into(),
            ip: Some(CAMERA_IP),
        },
        Plug {
            id: LIGHT_ID.into(),
            ip: Some(LIGHT_IP),
        },
    ]
}
/// Holds on the fixture with the rig's plugs managed, both plugs on.
fn open(dir: &Path, plugs: &Plugs) -> Holds {
    let holds = Holds::open_for_test_with(config(dir), switch(plugs));
    holds.manage_power_plugs(managed(), LAN.into());
    holds
}
fn sets(plugs: &Plugs) -> Vec<String> {
    plugs
        .requests()
        .into_iter()
        .filter(|r| r.starts_with("Switch.Set"))
        .collect()
}

/// Item 1: the record is kept while managed power is on and only then; a
/// live owner's is left alone by the watchdog (control); once its owner is
/// gone the sweep switches the camera's plug off, then the light's, and
/// removes the record. Managed power switched off removes it: nothing is
/// switched when that owner goes.
#[test]
fn the_managed_power_record_switches_the_plugs_off_when_its_owner_dies() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
    plugs.rig.set(crate::power::Outlet::Light, true).unwrap();
    // Managed power off: no record.
    let holds = open(dir.path(), &plugs);
    holds.guard_power(false).unwrap();
    assert!(!has_records(&records));
    holds.guard_power(true).unwrap();
    assert!(holds.power_guarded());
    assert!(has_records(&records));
    holds.guard_power(true).unwrap();
    assert_eq!(record_names(&records), [POWER_RECORD], "one record");
    plugs.clear();
    // The owner lives: the watchdog leaves it.
    assert!(sweep_with(&records, Some(&switch(&plugs))).is_empty());
    assert!(sets(&plugs).is_empty());
    // Switched off by the user: the record goes, nothing is switched.
    holds.guard_power(false).unwrap();
    assert!(!has_records(&records));
    holds.guard_power(true).unwrap();
    // The owner dies (its lease is dropped with it, not removed).
    drop(holds);
    let swept = sweep_with(&records, Some(&switch(&plugs)));
    assert_eq!(swept.len(), 1);
    assert_eq!(
        (swept[0].name.as_str(), swept[0].why, swept[0].released),
        (POWER_RECORD, "owner gone", true)
    );
    assert_eq!(
        sets(&plugs),
        [
            format!("Switch.Set {CAMERA_IP} {{\"id\":0,\"on\":false}}"),
            format!("Switch.Set {LIGHT_IP} {{\"id\":0,\"on\":false}}"),
        ]
    );
    assert!(!plugs.is_on(CAMERA_IP) && !plugs.is_on(LIGHT_IP));
    assert!(!has_records(&records));
}

/// Item 3: a start finds the record a dead host left and switches the
/// plugs off; its words say so. A plug that does not answer leaves the
/// record for the next pass and a standing alert in the camera's words.
#[test]
fn the_start_up_sweep_switches_off_what_a_dead_host_managed() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    // No record: nothing switched, nothing said.
    let holds = open(dir.path(), &plugs);
    assert_eq!(holds.power_at_start(), None);
    holds.guard_power(true).unwrap();
    drop(holds);
    plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
    plugs.clear();
    let holds = open(dir.path(), &plugs);
    assert_eq!(
        sets(&plugs),
        [format!("Switch.Set {CAMERA_IP} {{\"id\":0,\"on\":false}}")]
    );
    assert!(!plugs.is_on(CAMERA_IP));
    let words = holds.power_at_start().unwrap();
    assert!(
        words.starts_with("Strehl stopped while it managed the camera's power"),
        "{words}"
    );
    assert!(!has_records(&records));
    // The worker says it at start.
    let worker = crate::worker::Worker::with_factory(Box::new(|| bail!("no camera")));
    worker.attach_holds(Arc::new(holds));
    assert_eq!(worker.snapshot().message, words);
    // A camera plug that does not answer.
    let holds = open(dir.path(), &plugs);
    holds.guard_power(true).unwrap();
    drop(holds);
    plugs
        .camera_unreachable
        .store(true, std::sync::atomic::Ordering::SeqCst);
    let holds = open(dir.path(), &plugs);
    assert!(has_records(&records), "kept for the next pass");
    let alert = holds.public()["alerts"][0]["message"]
        .as_str()
        .unwrap()
        .to_owned();
    assert!(
        alert.starts_with("Strehl could not switch the camera's power off after a restart")
            && alert.ends_with("Switch the camera off and on by hand."),
        "{alert}"
    );
    assert_eq!(holds.power_at_start(), Some(alert));
    plugs
        .camera_unreachable
        .store(false, std::sync::atomic::Ordering::SeqCst);
    // The timer's pass (`--once`) gets it once the plug answers.
    assert!(sweep_with(&records, Some(&switch(&plugs)))[0].released);
    assert!(!has_records(&records));
}

/// The record is read by the watchdog's own process (`--hold-watchdog`):
/// its kind round-trips, and an older record still reads.
#[test]
fn the_power_record_round_trips() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let lease = Lease::create_standing(
        &records,
        POWER_RECORD,
        Undo::PowerOff {
            plugs: managed(),
            lan: LAN.into(),
        },
    )
    .unwrap();
    let read = read_record(&records.join(format!("{}.json", lease.record.id))).unwrap();
    assert_eq!(read, lease.record);
    assert_eq!((read.deadline_boot_ms, read.deadline_unix_ms), (0, 0));
    assert!(
        std::fs::read_to_string(records.join(format!("{}.json", lease.record.id)))
            .unwrap()
            .contains("\"kind\": \"power_off\"")
    );
    lease.remove();
}
