//! Test support: two studio plugs on a loopback server, every request
//! logged, so a test can see the exact sequence of requests a procedure
//! sends (frontier C5: "the host's power sequence is byte for byte
//! today's"). Private numeric addresses are routed to the loopback fixture
//! through a proxy; no real network or DNS answer can receive a request.
use super::*;
use axum::{
    Json, Router,
    extract::Path as UrlPath,
    http::{HeaderMap, StatusCode},
    response::{IntoResponse, Response},
    routing::post,
};
use std::{collections::HashMap, sync::atomic::AtomicBool};

pub(crate) const LIGHT_ID: &str = "shellyplugusg4-00000000000a";
pub(crate) const CAMERA_ID: &str = "shellyplugusg4-00000000000b";
pub(crate) const LIGHT_IP: Ipv4Addr = Ipv4Addr::new(10, 42, 17, 23);
pub(crate) const CAMERA_IP: Ipv4Addr = Ipv4Addr::new(10, 42, 17, 22);
/// What the fixture's light reads while on, and its voltage.
pub(crate) const LIGHT_WATTS: f64 = 168.2;
pub(crate) const VOLTS: f64 = 120.5;

/// The fixture: the rig on it, the log ("method host body" a request), and
/// the server, stopped when this is dropped.
pub(crate) struct Plugs {
    pub rig: Arc<RigPower>,
    pub log: Arc<Mutex<Vec<String>>>,
    /// The proxy URL the server answers on (`http://127.0.0.1:<port>`).
    pub proxy: String,
    /// Camera-safe: while set, the camera's plug answers nothing but 502.
    pub camera_unreachable: Arc<AtomicBool>,
    /// While set, the camera is not on USB (it went to standby).
    pub usb_gone: Arc<AtomicBool>,
    state: Arc<Mutex<HashMap<String, bool>>>,
    stop: Option<tokio::sync::oneshot::Sender<()>>,
    server: Option<thread::JoinHandle<()>>,
}

impl Drop for Plugs {
    fn drop(&mut self) {
        if let Some(stop) = self.stop.take() {
            let _ = stop.send(());
        }
        if let Some(server) = self.server.take() {
            let _ = server.join();
        }
    }
}

impl Plugs {
    /// Both plugs off, the light reporting power and voltage when on. The
    /// camera is on USB while its plug was last read on.
    pub(crate) fn start() -> Self {
        let log = Arc::new(Mutex::new(Vec::new()));
        let state: Arc<Mutex<HashMap<String, bool>>> = Arc::new(Mutex::new(HashMap::new()));
        let camera_unreachable = Arc::new(AtomicBool::new(false));
        let usb_gone = Arc::new(AtomicBool::new(false));
        let gone = usb_gone.clone();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        let address = listener.local_addr().unwrap();
        let (stop, done) = tokio::sync::oneshot::channel::<()>();
        let seen = log.clone();
        let plugs = state.clone();
        let unreachable = camera_unreachable.clone();
        let server = thread::spawn(move || {
            tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .unwrap()
                .block_on(async move {
                    let app = Router::new().route(
                        "/rpc/{method}",
                        post(
                            move |UrlPath(method): UrlPath<String>,
                                  headers: HeaderMap,
                                  Json(body): Json<Value>| {
                                let host = headers
                                    .get("host")
                                    .and_then(|h| h.to_str().ok())
                                    .unwrap_or("")
                                    .to_owned();
                                seen.lock().unwrap().push(format!("{method} {host} {body}"));
                                let light = host.starts_with(&LIGHT_IP.to_string());
                                let reply: Response = if !light
                                    && unreachable.load(std::sync::atomic::Ordering::SeqCst)
                                {
                                    StatusCode::BAD_GATEWAY.into_response()
                                } else {
                                    let mut on = plugs.lock().unwrap();
                                    let output = on.entry(host.clone()).or_insert(false);
                                    Json(match method.as_str() {
                                        "Shelly.GetDeviceInfo" => json!({
                                            "id": if light { LIGHT_ID } else { CAMERA_ID },
                                            "model": "S4PL-00116US", "gen": 4}),
                                        "Switch.Set" => {
                                            let was = *output;
                                            *output = body["on"].as_bool().unwrap_or(was);
                                            json!({"was_on": was})
                                        }
                                        _ => json!({"id": 0, "output": *output,
                                            "apower": if *output && light { LIGHT_WATTS } else { 0.0 },
                                            "voltage": VOLTS, "errors": []}),
                                    })
                                    .into_response()
                                };
                                async move { reply }
                            },
                        ),
                    );
                    axum::serve(tokio::net::TcpListener::from_std(listener).unwrap(), app)
                        .with_graceful_shutdown(async {
                            let _ = done.await;
                        })
                        .await
                        .unwrap();
                });
        });
        let proxy = format!("http://{address}");
        let rig = Arc::new(RigPower {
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
                .proxy(reqwest::Proxy::all(&proxy).unwrap())
                .retry(reqwest::retry::never())
                .build()
                .unwrap(),
            usb: Arc::new(move |rig| {
                Ok(usize::from(
                    rig.camera_on_since().is_some()
                        && !gone.load(std::sync::atomic::Ordering::SeqCst),
                ))
            }),
            operation: Mutex::new(()),
            readings: Mutex::new([None, None]),
            light_since: Mutex::new(None),
            camera_on: Mutex::new(CameraOn::default()),
        });
        Self {
            rig,
            log,
            proxy,
            camera_unreachable,
            usb_gone,
            state,
            stop: Some(stop),
            server: Some(server),
        }
    }

    /// The requests so far.
    pub(crate) fn requests(&self) -> Vec<String> {
        self.log.lock().unwrap().clone()
    }

    /// Forgets the requests so far.
    pub(crate) fn clear(&self) {
        self.log.lock().unwrap().clear();
    }

    /// Whether a plug is on now, as the fixture holds it (no request).
    pub(crate) fn is_on(&self, ip: Ipv4Addr) -> bool {
        let prefix = ip.to_string();
        self.state
            .lock()
            .unwrap()
            .iter()
            .any(|(host, on)| *on && host.split(':').next() == Some(prefix.as_str()))
    }
}
