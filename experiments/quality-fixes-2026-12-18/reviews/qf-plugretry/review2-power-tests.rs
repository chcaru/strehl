//! Review of qf-plugretry, delta round (head 2cb552a1a): power-level tests. A child module of `power`
//! (added in a scratch copy as `review2_power_tests`). The first round's stand-in, with the call deadline.
//! The stand-in is a raw HTTP server on 127.0.0.1 reached through a proxy, so
//! no request leaves the machine. It can hang a request (no reply at all),
//! answer slowly, refuse, or report a protection fault, and it keeps the
//! plugs' state per address.
use super::*;
use std::{
    collections::HashMap,
    io::{BufRead, BufReader, Write},
    net::{TcpListener, TcpStream},
};

pub(crate) const LIGHT_ID: &str = "shellyplugusg4-00000000000a";
pub(crate) const CAMERA_ID: &str = "shellyplugusg4-00000000000b";
pub(crate) const LIGHT_IP: Ipv4Addr = Ipv4Addr::new(10, 42, 17, 23);
pub(crate) const CAMERA_IP: Ipv4Addr = Ipv4Addr::new(10, 42, 17, 22);
/// An address on the capture LAN that a `.local` name may give.
pub(crate) const OTHER_IP: Ipv4Addr = Ipv4Addr::new(10, 42, 17, 99);

/// What the stand-in does with one request.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Act {
    /// Answers as a plug does, after this many milliseconds.
    Answer(u64),
    /// Never answers and does nothing (the connection is held, then closed).
    Hang,
    /// Acts (a switch is made), then never answers.
    ActThenHang,
    /// Answers a status read with a protection fault in `errors`.
    Fault,
    /// Answers with an RPC error object (a refusal).
    Refuse,
    /// Answers with HTTP 503.
    Busy,
    /// Another device holds the address: another id to the identity request,
    /// a plug's answers otherwise.
    OtherDevice,
}
type Script = Box<dyn FnMut(&str, Ipv4Addr) -> Act + Send>;

pub(crate) struct Stand {
    pub proxy: String,
    pub log: Arc<Mutex<Vec<(Instant, String, Ipv4Addr)>>>,
    pub on: Arc<Mutex<HashMap<Ipv4Addr, bool>>>,
    script: Arc<Mutex<Script>>,
}

fn identity_of(ip: Ipv4Addr) -> &'static str {
    if ip == LIGHT_IP {
        LIGHT_ID
    } else if ip == CAMERA_IP {
        CAMERA_ID
    } else {
        "shellyplugusg4-0000000000ff"
    }
}

fn serve(
    mut stream: TcpStream,
    log: Arc<Mutex<Vec<(Instant, String, Ipv4Addr)>>>,
    on: Arc<Mutex<HashMap<Ipv4Addr, bool>>>,
    script: Arc<Mutex<Script>>,
) {
    let mut reader = BufReader::new(stream.try_clone().unwrap());
    let mut first = String::new();
    if reader.read_line(&mut first).is_err() {
        return;
    }
    let mut length = 0usize;
    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).is_err() || line == "\r\n" || line.is_empty() {
            break;
        }
        if let Some(v) = line.to_ascii_lowercase().strip_prefix("content-length:") {
            length = v.trim().parse().unwrap_or(0);
        }
    }
    let mut body = vec![0u8; length];
    let _ = std::io::Read::read_exact(&mut reader, &mut body);
    let body: Value = serde_json::from_slice(&body).unwrap_or(Value::Null);
    // "POST http://10.42.17.23/rpc/Shelly.GetDeviceInfo HTTP/1.1"
    let url = first.split(' ').nth(1).unwrap_or("");
    let rest = url.trim_start_matches("http://");
    let (host, path) = rest.split_once('/').unwrap_or((rest, ""));
    let ip: Ipv4Addr = host.split(':').next().unwrap().parse().unwrap();
    let method = path.trim_start_matches("rpc/").to_owned();
    log.lock().unwrap().push((Instant::now(), method.clone(), ip));
    let act = (script.lock().unwrap())(&method, ip);
    let mut state = on.lock().unwrap();
    let output = *state.get(&ip).unwrap_or(&false);
    let switched = |state: &mut HashMap<Ipv4Addr, bool>| {
        if method == "Switch.Set" {
            state.insert(ip, body["on"].as_bool().unwrap_or(output));
        }
    };
    let (ms, fault, other) = match act {
        Act::Answer(ms) => (ms, false, false),
        Act::Fault => (0, true, false),
        Act::OtherDevice => (0, false, true),
        _ => (0, false, false),
    };
    let reply = match act {
        Act::Hang => None,
        Act::ActThenHang => {
            switched(&mut state);
            None
        }
        Act::Busy => Some(("503 Service Unavailable", "{}".to_owned(), 0)),
        Act::Refuse => Some((
            "200 OK",
            json!({"id":1,"src":"x","error":{"code":-103,"message":"refused"}}).to_string(),
            0,
        )),
        Act::Answer(_) | Act::Fault | Act::OtherDevice => {
            let value = match method.as_str() {
                "Shelly.GetDeviceInfo" => {
                    let id = if other { "shellyplugusg4-0000000000ff" } else { identity_of(ip) };
                    json!({"id": id, "model": "S4PL-00116US", "gen": 4})
                }
                "Switch.Set" => {
                    switched(&mut state);
                    json!({"was_on": output})
                }
                _ => {
                    let now = *state.get(&ip).unwrap_or(&false);
                    let errors = if fault { json!(["overtemp"]) } else { json!([]) };
                    json!({"id":0,"output":now,"apower": if now { 150.0 } else { 0.0 },
                        "voltage":120.0,"errors":errors})
                }
            };
            Some(("200 OK", value.to_string(), ms))
        }
    };
    drop(state);
    match reply {
        None => {
            // Hold the connection past any client wait, then close it.
            thread::sleep(Duration::from_secs(8));
        }
        Some((status, text, ms)) => {
            thread::sleep(Duration::from_millis(ms));
            let _ = write!(
                stream,
                "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{text}",
                text.len()
            );
            let _ = stream.flush();
        }
    }
}

impl Stand {
    pub(crate) fn start() -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let proxy = format!("http://{}", listener.local_addr().unwrap());
        let log = Arc::new(Mutex::new(Vec::new()));
        let on = Arc::new(Mutex::new(HashMap::new()));
        let script: Arc<Mutex<Script>> = Arc::new(Mutex::new(Box::new(|_, _| Act::Answer(0))));
        let (l, o, s) = (log.clone(), on.clone(), script.clone());
        thread::spawn(move || {
            for stream in listener.incoming().flatten() {
                let (l, o, s) = (l.clone(), o.clone(), s.clone());
                thread::spawn(move || serve(stream, l, o, s));
            }
        });
        Self {
            proxy,
            log,
            on,
            script,
        }
    }
    pub(crate) fn script(&self, f: impl FnMut(&str, Ipv4Addr) -> Act + Send + 'static) {
        *self.script.lock().unwrap() = Box::new(f);
    }
    pub(crate) fn requests(&self) -> Vec<(String, Ipv4Addr)> {
        self.log
            .lock()
            .unwrap()
            .iter()
            .map(|(_, m, ip)| (m.clone(), *ip))
            .collect()
    }
    pub(crate) fn count(&self, method: &str, ip: Ipv4Addr) -> usize {
        self.requests()
            .iter()
            .filter(|(m, i)| m == method && *i == ip)
            .count()
    }
    pub(crate) fn is_on(&self, ip: Ipv4Addr) -> bool {
        *self.on.lock().unwrap().get(&ip).unwrap_or(&false)
    }
    pub(crate) fn clear(&self) {
        self.log.lock().unwrap().clear();
    }
}

fn no_name(_: &str) -> std::io::Result<Vec<IpAddr>> {
    Err(std::io::Error::new(std::io::ErrorKind::NotFound, "no lookup in tests"))
}
/// A lookup that takes 1 s and finds nothing (a stand-in for an mDNS miss).
fn slow_no_name(_: &str) -> std::io::Result<Vec<IpAddr>> {
    thread::sleep(Duration::from_secs(1));
    Err(std::io::Error::new(std::io::ErrorKind::NotFound, "slow miss"))
}
/// A lookup that gives another address on the capture LAN.
fn other_name(_: &str) -> std::io::Result<Vec<IpAddr>> {
    Ok(vec![IpAddr::V4(OTHER_IP)])
}
/// A lookup that gives an address off the capture LAN, a public one, and
/// another on the LAN.
fn mixed_name(_: &str) -> std::io::Result<Vec<IpAddr>> {
    Ok(vec![
        IpAddr::V4(Ipv4Addr::new(10, 99, 0, 1)),
        IpAddr::V4(Ipv4Addr::new(192, 0, 2, 5)),
        IpAddr::V4(OTHER_IP),
    ])
}

/// The rig on the stand-in: the host's own client wait (3 s) unless given.
pub(crate) fn rig_on(stand: &Stand, retry: Retry, wait: Duration, resolve: Resolve) -> RigPower {
    RigPower {
        warmup: AtomicU32::new(0),
        config: PowerConfig {
            light: Plug {
                id: LIGHT_ID.into(),
                ip: Some(LIGHT_IP),
            },
            camera: Plug {
                id: CAMERA_ID.into(),
                ip: Some(CAMERA_IP),
            },
            warmup_seconds: 0,
        },
        lan: Lan::parse("10.42.17.0/24").unwrap(),
        client: Client::builder()
            .proxy(reqwest::Proxy::all(&stand.proxy).unwrap())
            .redirect(Policy::none())
            .retry(reqwest::retry::never())
            .timeout(wait)
            .build()
            .unwrap(),
        usb: Arc::new(|_| Ok(0)),
        retry,
        resolve,
        silent: [AtomicBool::new(false), AtomicBool::new(false)],
        operation: Mutex::new(()),
        readings: Mutex::new([None, None]),
        light_since: Mutex::new(None),
        camera_on: Mutex::new(CameraOn::default()),
    }
}
const HOST_WAIT: Duration = Duration::from_secs(3);

fn timed<T>(what: &str, f: impl FnOnce() -> T) -> (T, Duration) {
    let t = Instant::now();
    let r = f();
    let took = t.elapsed();
    println!("REVIEW-TIMING {what}: {:.2} s", took.as_secs_f64());
    (r, took)
}

// ----- (f) time bounds at the host's own timings -----

/// A plug that never answers (every request hangs), the host's tries and
/// wait, no name: the lane's 23 s.
#[test]
fn review_timing_silent_plug_no_name() {
    let stand = Stand::start();
    stand.script(|_, _| Act::Hang);
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, no_name);
    let (r, took) = timed("silent plug, set, no name", || rig.set(Outlet::Light, false));
    assert!(r.is_err());
    assert_eq!(stand.count("Shelly.GetDeviceInfo", LIGHT_IP), 6);
    assert!(took >= Duration::from_secs(22) && took < Duration::from_secs(26), "{took:?}");
}

/// The same with a name lookup that takes 1 s and finds nothing: 23 s + 6L.
#[test]
fn review_timing_silent_plug_slow_name() {
    let stand = Stand::start();
    stand.script(|_, _| Act::Hang);
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, slow_no_name);
    let (r, took) = timed("silent plug, set, 1 s lookup", || rig.set(Outlet::Light, false));
    assert!(r.is_err());
    assert!(took >= Duration::from_secs(28) && took < Duration::from_secs(32), "{took:?}");
}

/// The configured address and the address the name gives both silent: each
/// try waits for two identity requests (not in the lane's 23 s bound).
#[test]
fn review_timing_silent_plug_name_gives_another_silent_address() {
    let stand = Stand::start();
    stand.script(|_, _| Act::Hang);
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, other_name);
    let (r, took) = timed("silent plug, set, name gives a second silent address", || {
        rig.set(Outlet::Light, false)
    });
    assert!(r.is_err());
    println!("REVIEW second address tries: {}", stand.count("Shelly.GetDeviceInfo", OTHER_IP));
    assert!(took < Duration::from_secs(45), "{took:?}");
}

/// The sequence that maximises a set's time without a second address: every
/// request answered just inside the wait except the switch, lost before the
/// plug acts, and its read-back, which hangs. Each try is then about four
/// waits long and the switch is never made.
#[test]
fn review_timing_slow_plug_that_loses_the_switch() {
    let stand = Stand::start();
    let mut statuses = 0;
    stand.script(move |method, _| match method {
        "Switch.Set" => Act::Hang,
        "Switch.GetStatus" => {
            statuses += 1;
            // Before the switch: answered slowly; its read-back: hangs.
            if statuses % 2 == 1 {
                Act::Answer(2800)
            } else {
                Act::Hang
            }
        }
        _ => Act::Answer(2800),
    });
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, no_name);
    let (r, took) = timed("slow plug, switch lost, read-back lost", || {
        rig.set(Outlet::Light, true)
    });
    assert!(r.is_err());
    assert!(took < Duration::from_secs(45), "{took:?}");
}

/// A read's maximum at the host's timings: identity answered slowly, the
/// read lost, six times.
#[test]
fn review_timing_slow_plug_read() {
    let stand = Stand::start();
    stand.script(|method, _| match method {
        "Switch.GetStatus" => Act::Hang,
        _ => Act::Answer(2800),
    });
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, no_name);
    let (r, took) = timed("slow plug, read lost", || rig.read(Outlet::Camera));
    assert!(r.is_err());
    assert!(took < Duration::from_secs(45), "{took:?}");
}

// ----- (c) identity on every try -----

/// The configured address does not answer; the name gives an address off
/// the LAN, a public one and one on the LAN where another device answers.
/// Only the LAN address is asked, it is refused at once (one try, no
/// switch), and nothing is ever switched.
#[test]
fn review_a_name_that_resolves_elsewhere_is_never_trusted() {
    let stand = Stand::start();
    stand.script(|_, ip| if ip == LIGHT_IP { Act::Hang } else { Act::Answer(0) });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(500), mixed_name);
    let e = rig.set(Outlet::Light, true).unwrap_err();
    assert!(format!("{e:#}").contains("Outlet identity mismatch"), "{e:#}");
    assert!(!unanswered(&e));
    let asked: Vec<Ipv4Addr> = stand.requests().iter().map(|(_, ip)| *ip).collect();
    assert_eq!(asked, [LIGHT_IP, OTHER_IP], "{asked:?}");
    assert_eq!(stand.count("Switch.Set", OTHER_IP) + stand.count("Switch.Set", LIGHT_IP), 0);
    assert!(!stand.is_on(OTHER_IP));
}

/// The identity is checked on every try, not only on the first: the plug
/// answers as itself, its read is lost, and on the next try another device
/// holds the address. It must be refused and never switched. (A mutant that
/// keeps the address verified on the first try passes every lane test.)
#[test]
fn review_a_device_that_replaces_the_plug_between_tries_is_never_switched() {
    let stand = Stand::start();
    let mut n = 0;
    stand.script(move |method, _| {
        n += 1;
        match (n, method) {
            (1, _) => Act::Answer(0),
            (2, "Switch.GetStatus") => Act::Hang,
            _ => Act::OtherDevice,
        }
    });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(500), no_name);
    let e = rig.set(Outlet::Light, true).unwrap_err();
    assert!(format!("{e:#}").contains("Outlet identity mismatch"), "{e:#}");
    assert_eq!(stand.count("Switch.Set", LIGHT_IP), 0, "{:?}", stand.requests());
    assert_eq!(stand.count("Shelly.GetDeviceInfo", LIGHT_IP), 2, "{:?}", stand.requests());
    assert!(!stand.is_on(LIGHT_IP));
}

const FAST_REVIEW: Retry = Retry {
    tries: 6,
    wait: Duration::from_millis(100),
    deadline: Duration::from_secs(30),
};

// ----- (d) what counts as transport -----

/// A protection fault is an answer: one try, no switch, not retried.
#[test]
fn review_a_protection_fault_is_final() {
    let stand = Stand::start();
    stand.script(|method, _| {
        if method == "Switch.GetStatus" {
            Act::Fault
        } else {
            Act::Answer(0)
        }
    });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(500), no_name);
    let e = rig.set(Outlet::Light, true).unwrap_err();
    assert!(format!("{e:#}").contains("protection fault"), "{e:#}");
    assert!(!unanswered(&e));
    assert_eq!(stand.count("Shelly.GetDeviceInfo", LIGHT_IP), 1);
    assert_eq!(stand.count("Switch.Set", LIGHT_IP), 0);
    // Switching off is not refused by a fault (as at the base).
    assert!(rig.set(Outlet::Light, false).is_ok());
}

/// An RPC error object is final; HTTP 503 is tried again (recorded, not a
/// verdict: the plug's documentation gives no 503 meaning).
#[test]
fn review_a_refusal_is_final_and_a_503_is_retried() {
    let stand = Stand::start();
    stand.script(|method, _| {
        if method == "Switch.Set" {
            Act::Refuse
        } else {
            Act::Answer(0)
        }
    });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(500), no_name);
    let e = rig.set(Outlet::Light, true).unwrap_err();
    assert!(!unanswered(&e), "{e:#}");
    assert_eq!(stand.count("Switch.Set", LIGHT_IP), 1);
    stand.clear();
    stand.script(|_, _| Act::Busy);
    let e = rig.set(Outlet::Light, true).unwrap_err();
    println!("REVIEW-503 {e:#}");
    println!("REVIEW-503 identity requests: {}", stand.count("Shelly.GetDeviceInfo", LIGHT_IP));
}

/// A switch made and its reply lost on every try: the first try makes it,
/// the second finds it made. One switch request in all.
#[test]
fn review_a_switch_made_with_every_reply_lost_is_sent_once() {
    let stand = Stand::start();
    stand.script(|method, _| {
        if method == "Switch.Set" {
            Act::ActThenHang
        } else {
            Act::Answer(0)
        }
    });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(500), no_name);
    assert_eq!(rig.set(Outlet::Light, true).unwrap()["on"], true);
    assert_eq!(stand.count("Switch.Set", LIGHT_IP), 1);
    assert!(stand.is_on(LIGHT_IP));
}

// ----- (g, e) the dropping stand-in, same input as on the base -----

fn drops(seed: u64, p: f64) -> impl FnMut() -> bool {
    let mut x = seed;
    move || {
        x = x
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        ((x >> 11) as f64 / (1u64 << 53) as f64) < p
    }
}

/// 30 calls with 25 % of requests lost (half before the plug acts, half
/// after): the count of failed calls. The same input runs on the base.
#[test]
fn review_dropping_stand_in_failed_calls() {
    let stand = Stand::start();
    let mut lost = drops(7, 0.25);
    let mut kind = drops(11, 0.5);
    stand.script(move |_, _| {
        if lost() {
            if kind() { Act::Hang } else { Act::ActThenHang }
        } else {
            Act::Answer(0)
        }
    });
    let rig = rig_on(&stand, FAST_REVIEW, Duration::from_millis(400), no_name);
    let mut failed = 0;
    let mut wrong = 0;
    for i in 0..10 {
        let on = i % 2 == 0;
        for r in [rig.set(Outlet::Light, on), rig.read(Outlet::Light), rig.set(Outlet::Light, on)] {
            match r {
                Ok(v) if v["on"] == on => {}
                Ok(_) => wrong += 1,
                Err(_) => failed += 1,
            }
        }
    }
    println!("REVIEW-DROPPING head: failed {failed} of 30, wrong state {wrong}");
    assert_eq!((failed, wrong), (0, 0));
}

// ----- delta round: the deadline -----

/// The sequence that maximises a set under the deadline: two slow tries
/// whose switch is lost (about 11.8 s each), one silent try (3 s) that ends
/// just before 29 s, so a last slow try still starts under 30 s.
#[test]
fn review_timing_deadline_maximiser() {
    let stand = Stand::start();
    let t0 = Instant::now();
    let mut statuses = 0;
    stand.script(move |method, _| {
        let at = t0.elapsed();
        // Third try (about 25.6 s to 28.6 s): the identity request hangs.
        if method == "Shelly.GetDeviceInfo" && at > Duration::from_secs(25) && at < Duration::from_secs(28) {
            return Act::Hang;
        }
        match method {
            "Switch.Set" => Act::Hang,
            "Switch.GetStatus" => {
                statuses += 1;
                if statuses % 2 == 1 { Act::Answer(2800) } else { Act::Hang }
            }
            _ => Act::Answer(2800),
        }
    });
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, no_name);
    let (r, took) = timed("deadline maximiser, set", || rig.set(Outlet::Light, true));
    let e = r.unwrap_err();
    println!("REVIEW deadline maximiser words: {e:#}");
    println!("REVIEW deadline maximiser identity requests: {}", stand.count("Shelly.GetDeviceInfo", LIGHT_IP));
    assert!(took < Duration::from_secs(45), "{took:?}");
}

/// The switch is made on the last try and every reply after it is lost: the
/// call fails as "did not answer" (true), and a later read finds it made.
#[test]
fn review_a_switch_made_on_the_last_try_is_reported_as_unanswered() {
    let stand = Stand::start();
    stand.script(|method, _| match method {
        "Switch.Set" => Act::ActThenHang,
        "Switch.GetStatus" => Act::Answer(2800),
        _ => Act::Answer(2800),
    });
    // Every try: identity 2.8, read 2.8 (off at first), set made, read-back
    // answered on: the first try succeeds. To place the switch on the last
    // try, the first tries lose their switch before the plug acts.
    let n = Arc::new(Mutex::new(0u32));
    let m = n.clone();
    let t0 = Instant::now();
    stand.script(move |method, _| match method {
        "Switch.Set" => {
            *m.lock().unwrap() += 1;
            if t0.elapsed() > Duration::from_secs(24) { Act::ActThenHang } else { Act::Hang }
        }
        "Switch.GetStatus" if t0.elapsed() > Duration::from_secs(24) && *m.lock().unwrap() >= 3 => Act::Hang,
        _ => Act::Answer(2800),
    });
    let rig = rig_on(&stand, Retry::CALL, HOST_WAIT, no_name);
    let (r, took) = timed("switch made on the last try", || rig.set(Outlet::Light, true));
    let e = r.unwrap_err();
    println!("REVIEW last-try switch: {e:#}; unanswered {}; plug on {}", unanswered(&e), stand.is_on(LIGHT_IP));
    assert!(unanswered(&e));
    assert!(rig.light_on_for().is_none(), "warm-up started for a switch not confirmed");
    let _ = took;
}
