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
    holds.set_power_engaged(true);
    assert!(holds.power_guarded());
    assert!(has_records(&records));
    holds.guard_power(true).unwrap();
    holds.set_power_engaged(true);
    assert_eq!(record_names(&records), [POWER_RECORD], "one record");
    plugs.clear();
    // The owner lives: the watchdog leaves it.
    assert!(sweep_with(&records, Some(&switch(&plugs))).is_empty());
    assert!(sets(&plugs).is_empty());
    // Switched off by the user: the record goes, nothing is switched.
    holds.guard_power(false).unwrap();
    assert!(!has_records(&records));
    holds.guard_power(true).unwrap();
    holds.set_power_engaged(true);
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
    holds.set_power_engaged(true);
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
    holds.set_power_engaged(true);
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
    // Review finding 1: this run adopted it, so the timer's pass leaves it
    // while this run lives; this run pays it once the plug answers.
    assert!(sweep_with(&records, Some(&switch(&plugs))).is_empty());
    assert!(holds.pay_power_debt());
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
            engaged: false,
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

/// The review of camera-safe, finding 1 (the reviewer's case): run A died
/// managing power; run B started while the camera's plug did not answer, so
/// its start-up sweep could not cut. The owner then took the camera back
/// under B (managed power switched on, the camera on). A's record must not
/// cut B's live session.
#[test]
fn review_a_stale_record_does_not_cut_a_later_session() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    let a = open(dir.path(), &plugs);
    a.guard_power(true).unwrap();
    a.set_power_engaged(true);
    drop(a);
    plugs
        .camera_unreachable
        .store(true, std::sync::atomic::Ordering::SeqCst);
    let b = open(dir.path(), &plugs);
    assert!(has_records(&records));
    plugs
        .camera_unreachable
        .store(false, std::sync::atomic::Ordering::SeqCst);
    b.guard_power(true).unwrap();
    b.set_power_engaged(true);
    plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
    plugs.clear();
    let swept = sweep_with(&records, Some(&switch(&plugs)));
    assert!(
        plugs.is_on(CAMERA_IP),
        "the live session was cut: {:?} {:?}",
        swept
            .iter()
            .map(|s| (s.name.clone(), s.released))
            .collect::<Vec<_>>(),
        sets(&plugs)
    );
}

/// The ruling's other half: run B, which owes run A's cut, dies before it
/// can pay it (the plug never answered while B lived). The cut must still
/// happen at the next pass.
#[test]
fn a_debt_left_by_a_host_that_died_too_is_still_paid() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    let a = open(dir.path(), &plugs);
    a.guard_power(true).unwrap();
    a.set_power_engaged(true);
    drop(a);
    plugs
        .camera_unreachable
        .store(true, std::sync::atomic::Ordering::SeqCst);
    let b = open(dir.path(), &plugs);
    drop(b);
    plugs
        .camera_unreachable
        .store(false, std::sync::atomic::Ordering::SeqCst);
    plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
    plugs.clear();
    let swept = sweep_with(&records, Some(&switch(&plugs)));
    assert!(swept.iter().any(|s| s.name == POWER_RECORD && s.released));
    assert!(!plugs.is_on(CAMERA_IP), "{:?}", sets(&plugs));
    assert!(!has_records(&records));
}

/// The ruling's rule: the run that could not cut adopts the dead run's
/// record (a watchdog leaves it alone while this run lives), retries the cut
/// it owes and pays it once the plug answers, but never during a connect
/// request, and not at all once the camera has been taken back.
#[test]
fn the_owed_cut_is_paid_once_the_plug_answers_unless_the_camera_is_taken_back() {
    let owe = |dir: &Path, plugs: &Plugs| {
        let a = open(dir, plugs);
        a.guard_power(true).unwrap();
        a.set_power_engaged(true);
        drop(a);
        plugs
            .camera_unreachable
            .store(true, std::sync::atomic::Ordering::SeqCst);
        let b = open(dir, plugs);
        plugs
            .camera_unreachable
            .store(false, std::sync::atomic::Ordering::SeqCst);
        plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
        plugs.clear();
        b
    };
    // Paid by this run once the plug answers; a watchdog never takes it.
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    let b = owe(dir.path(), &plugs);
    assert!(b.power_debt());
    assert_eq!(b.public()["alerts"].as_array().unwrap().len(), 1);
    assert!(
        sweep_with(&records, Some(&switch(&plugs))).is_empty(),
        "adopted"
    );
    assert!(plugs.is_on(CAMERA_IP));
    assert!(b.pay_power_debt());
    assert!(!plugs.is_on(CAMERA_IP), "paid");
    assert!(!b.power_debt() && !has_records(&records));
    assert!(b.public()["alerts"].as_array().unwrap().is_empty());
    // Paused while a connect request is under way; dropped when it takes
    // the camera back.
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    let b = owe(dir.path(), &plugs);
    b.camera_claim();
    assert!(!b.pay_power_debt(), "no retry during a request");
    b.camera_claim_end(false);
    assert!(b.power_debt(), "a request that failed keeps the debt");
    b.camera_claim();
    b.camera_claim_end(true);
    assert!(!b.power_debt() && !has_records(&records));
    assert!(!b.pay_power_debt());
    assert!(sweep_with(&records, Some(&switch(&plugs))).is_empty());
    assert!(plugs.is_on(CAMERA_IP), "taken back: never cut");
    assert!(sets(&plugs).is_empty(), "{:?}", sets(&plugs));
    // Managed power switched on drops it too.
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let b = owe(dir.path(), &plugs);
    b.drop_power_debt();
    assert!(!b.power_debt() && !b.pay_power_debt());
    assert!(plugs.is_on(CAMERA_IP));
}

/// Through the worker: a Connect that connects drops the debt.
#[test]
fn a_connect_takes_the_camera_back_and_drops_the_debt() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let a = open(dir.path(), &plugs);
    a.guard_power(true).unwrap();
    a.set_power_engaged(true);
    drop(a);
    plugs
        .camera_unreachable
        .store(true, std::sync::atomic::Ordering::SeqCst);
    let b = Arc::new(open(dir.path(), &plugs));
    plugs
        .camera_unreachable
        .store(false, std::sync::atomic::Ordering::SeqCst);
    assert!(b.power_debt());
    let worker = crate::worker::Worker::with_factory(Box::new(|| {
        Ok(Box::new(crate::backend::Demo {
            delay_ms: 0,
            ..crate::backend::Demo::default()
        }))
    }));
    worker.attach_holds(b.clone());
    worker
        .send(worker.snapshot().revision, crate::worker::Action::Connect)
        .unwrap();
    let end = Instant::now() + Duration::from_secs(10);
    while worker.snapshot().command_pending || !worker.snapshot().connected {
        assert!(Instant::now() < end, "{}", worker.snapshot().message);
        thread::sleep(Duration::from_millis(10));
    }
    assert!(!b.power_debt(), "taken back");
}
