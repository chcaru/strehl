//! Review of qf-plugretry: the same stand-in and inputs on the BASE commit 343247a60 (one try per call).
//! A child module of `power` in a scratch copy of the base (`review_base_power_tests`).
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


/// The base's rig on the stand-in (no retry fields at the base).
fn rig_on(stand: &Stand, wait: Duration) -> RigPower {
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
        operation: Mutex::new(()),
        readings: Mutex::new([None, None]),
        light_since: Mutex::new(None),
        camera_on: Mutex::new(CameraOn::default()),
    }
}

fn drops(seed: u64, p: f64) -> impl FnMut() -> bool {
    let mut x = seed;
    move || {
        x = x
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        ((x >> 11) as f64 / (1u64 << 53) as f64) < p
    }
}

/// The lane's dropping input on the base: 30 calls with 25 % of requests lost
/// (half before the plug acts, half after). The base makes one try a call.
#[test]
fn review_base_dropping_stand_in_failed_calls() {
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
    let rig = rig_on(&stand, Duration::from_millis(400));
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
    println!("REVIEW-DROPPING base: failed {failed} of 30, wrong state {wrong}");
    assert_eq!((failed, wrong), (0, 0), "the base fails calls the lane's stand-in passes");
}

/// The base's time for one call to a silent plug and to the slowest plug, at
/// the host's 3 s wait (for the delay against today).
#[test]
fn review_base_timing_one_try() {
    let stand = Stand::start();
    stand.script(|_, _| Act::Hang);
    let rig = rig_on(&stand, Duration::from_secs(3));
    let t = Instant::now();
    assert!(rig.set(Outlet::Light, false).is_err());
    println!("REVIEW-TIMING base silent plug, set: {:.2} s", t.elapsed().as_secs_f64());
    let mut statuses = 0;
    stand.script(move |method, _| match method {
        "Switch.Set" => Act::Hang,
        "Switch.GetStatus" => {
            statuses += 1;
            if statuses % 2 == 1 { Act::Answer(2800) } else { Act::Hang }
        }
        _ => Act::Answer(2800),
    });
    let t = Instant::now();
    assert!(rig.set(Outlet::Light, true).is_err());
    println!("REVIEW-TIMING base slow plug, switch lost, read-back lost: {:.2} s", t.elapsed().as_secs_f64());
}
