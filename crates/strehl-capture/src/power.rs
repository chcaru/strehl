//! Local Shelly outlets bound to the rig by device ID. Only the camera worker switches power.
use crate::lan::Lan;
use anyhow::{Context, Result, bail, ensure};
use reqwest::{blocking::Client, redirect::Policy};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    io::Read,
    net::{IpAddr, Ipv4Addr, ToSocketAddrs},
    sync::{
        Arc, Mutex,
        atomic::{AtomicU32, Ordering},
    },
    thread,
    time::{Duration, Instant},
};

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Outlet {
    Light,
    Camera,
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plug {
    pub id: String,
    pub ip: Option<Ipv4Addr>,
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PowerConfig {
    pub light: Plug,
    pub camera: Plug,
    #[serde(default = "default_warmup")]
    pub warmup_seconds: u32,
}
fn default_warmup() -> u32 {
    5
}
/// How many cameras of the kind the host drives are on USB now (the A7CR's
/// count on the Linux host), read through the rig so a simulator can answer
/// from its plug. Used to see the camera appear after its plug is switched on
/// and go after its standby.
pub type UsbCount = Arc<dyn Fn(&RigPower) -> Result<usize> + Send + Sync>;

/// Debug builds only: routes every plug request through this loopback HTTP
/// proxy (`http://127.0.0.1:<port>`), for process-level tests of the demo
/// host and its watchdog against a simulated plug. A release build never
/// reads it.
pub const TEST_PLUG_PROXY_ENV: &str = "STREHL_TEST_PLUG_PROXY";

/// The HTTP client every plug request goes through: no proxy, no redirect,
/// no retry, three seconds. In a debug build [`TEST_PLUG_PROXY_ENV`] may
/// route it to a loopback fixture.
pub(crate) fn plug_client() -> Result<Client> {
    let builder = Client::builder()
        .redirect(Policy::none())
        .retry(reqwest::retry::never())
        .timeout(Duration::from_secs(3));
    #[cfg(debug_assertions)]
    if let Some(proxy) = std::env::var(TEST_PLUG_PROXY_ENV).ok().filter(|v| {
        v.strip_prefix("http://127.0.0.1:")
            .is_some_and(|port| port.parse::<u16>().is_ok())
    }) {
        return Ok(builder.proxy(reqwest::Proxy::all(proxy)?).build()?);
    }
    Ok(builder.no_proxy().build()?)
}

pub struct RigPower {
    config: PowerConfig,
    warmup: AtomicU32,
    lan: Lan,
    client: Client,
    usb: UsbCount,
    // Serialize a reading and its publication with a write and its readback.
    // State requests only read the cache, never wait for a plug.
    operation: Mutex<()>,
    readings: Mutex<[Option<(Instant, Value)>; 2]>,
    /// When this controller switched the light on; `None` when it is off or
    /// was found on (how long it has been warm is then unknown).
    light_since: Mutex<Option<Instant>>,
    /// When the camera's plug was first read on (survey 2026-12-05 B1, C15:
    /// the picture walks about 1 px a minute in the first minutes after the
    /// camera is powered); `known` once a reading has said off first, so the
    /// age is not only a lower bound from this controller's start.
    camera_on: Mutex<CameraOn>,
}

#[derive(Clone, Copy, Debug, Default)]
struct CameraOn {
    since: Option<Instant>,
    known: bool,
    seen_off: bool,
}

impl CameraOn {
    /// A reading of the camera's plug: on, off, or no answer (`None`).
    fn read(&mut self, on: Option<bool>, now: Instant) {
        match on {
            Some(true) if self.since.is_none() => {
                self.since = Some(now);
                self.known = self.seen_off;
            }
            Some(false) => {
                self.since = None;
                self.known = false;
                self.seen_off = true;
            }
            _ => {}
        }
    }
}
impl RigPower {
    pub fn new(config: PowerConfig, lan: Lan) -> Result<Arc<Self>> {
        Self::with_usb(config, lan, Arc::new(|_| crate::ptp::a7cr_usb_count()))
    }
    /// [`RigPower::new`], the camera's USB presence read by `usb` (a
    /// simulator's own).
    pub fn with_usb(config: PowerConfig, lan: Lan, usb: UsbCount) -> Result<Arc<Self>> {
        for plug in [&config.light, &config.camera] {
            ensure!(
                plug.id
                    .strip_prefix("shellyplugusg4-")
                    .is_some_and(|id| id.len() == 12
                        && id
                            .bytes()
                            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())),
                "Expected a Shelly Plug US Gen4 device ID"
            );
            if let Some(ip) = plug.ip {
                ensure!(
                    ip.is_private() && lan.permits(IpAddr::V4(ip)),
                    "Outlet IP is outside the configured capture LAN"
                );
            }
        }
        ensure!(
            config.light.id != config.camera.id
                && (config.light.ip.is_none() || config.light.ip != config.camera.ip),
            "Light and camera must be different plugs"
        );
        ensure!(
            config.warmup_seconds <= 300,
            "Light warmup exceeds five minutes"
        );
        let rig = Arc::new(Self {
            warmup: AtomicU32::new(config.warmup_seconds),
            config,
            lan,
            client: plug_client()?,
            usb,
            operation: Mutex::new(()),
            readings: Mutex::new([None, None]),
            light_since: Mutex::new(None),
            camera_on: Mutex::new(CameraOn::default()),
        });
        let weak = Arc::downgrade(&rig);
        thread::Builder::new()
            .name("studio-power-status".into())
            .spawn(move || {
                while let Some(rig) = weak.upgrade() {
                    for device in [Outlet::Light, Outlet::Camera] {
                        let _ = rig.read(device);
                    }
                    drop(rig);
                    thread::sleep(Duration::from_secs(4));
                }
            })?;
        Ok(rig)
    }
    /// How long the light has been on since this controller switched it
    /// on (plan Q3): `None` when it is off, was switched on elsewhere, or
    /// its last reading says off.
    pub fn light_on_for(&self) -> Option<Duration> {
        let since = (*self.light_since.lock().unwrap())?;
        let off = self.readings.lock().unwrap()[Outlet::Light as usize]
            .as_ref()
            .is_some_and(|(_, reading)| reading["on"] == false);
        (!off).then(|| since.elapsed())
    }
    /// How long the camera's plug has been on, and whether that is known
    /// (`false`: on since at least this controller's first reading).
    pub fn camera_on_for(&self) -> Option<(Duration, bool)> {
        let c = *self.camera_on.lock().unwrap();
        c.since.map(|t| (t.elapsed(), c.known))
    }
    /// When the camera's plug was first read on since it was last read off
    /// (`None` while it reads off or has not been read).
    pub fn camera_on_since(&self) -> Option<Instant> {
        self.camera_on.lock().unwrap().since
    }
    /// How many cameras are on USB now ([`UsbCount`]).
    pub fn camera_usb_count(&self) -> Result<usize> {
        (self.usb)(self)
    }
    /// The plugs this controller switches: the camera's first, then the
    /// light's.
    pub fn plugs(&self) -> [&Plug; 2] {
        [&self.config.camera, &self.config.light]
    }
    /// Frontier C5 step 3: the lamp's history for the journal, from what
    /// this controller already holds (no request to a plug): how long the
    /// light has been on since this controller switched it on (`null` when
    /// it was found on, is powered by hand, or reads off), its plug's last
    /// power and voltage readings (`null` when the plug does not report
    /// them), and how old that reading is. For diagnosis only: the plug is
    /// read about every four seconds, so a reading is not synchronous with
    /// an exposure.
    pub fn lamp_record(&self) -> Value {
        let on_for = self.light_on_for().map(|d| d.as_secs_f64());
        let guard = self.readings.lock().unwrap();
        let (age, reading) = match &guard[Outlet::Light as usize] {
            Some((when, value)) => (Some(when.elapsed().as_secs_f64()), Some(value)),
            None => (None, None),
        };
        let field = |key: &str| reading.and_then(|r| r[key].as_f64());
        json!({"on_for_s":on_for,"watts":field("watts"),"voltage":field("voltage"),
            "reading_age_s":age})
    }
    pub fn warmup_seconds(&self) -> u32 {
        self.warmup.load(Ordering::Relaxed)
    }
    pub fn set_warmup(&self, seconds: u32) {
        self.warmup.store(seconds, Ordering::Relaxed);
    }
    pub fn status(&self) -> Value {
        let guard = self.readings.lock().unwrap();
        let sample = |index: usize| match &guard[index] {
            Some((when, value)) if when.elapsed() < Duration::from_secs(20) => value.clone(),
            _ => json!({"error":"Waiting for outlet status"}),
        };
        let mut camera = sample(1);
        if let (Some((age, known)), Some(c)) = (self.camera_on_for(), camera.as_object_mut()) {
            c.insert("on_for_s".into(), json!(age.as_secs()));
            c.insert("on_for_known".into(), json!(known));
        }
        let mut light = sample(0);
        drop(guard);
        // C5 step 3: the light's time on, when this controller switched it
        // on (absent otherwise: found on, or powered by hand).
        if let (Some(age), Some(l)) = (self.light_on_for(), light.as_object_mut()) {
            l.insert("on_for_s".into(), json!(age.as_secs()));
        }
        json!({"light":light,"camera":camera,"warmup_seconds":self.warmup_seconds()})
    }
    fn rpc(&self, ip: Ipv4Addr, method: &str, params: Value) -> Result<Value> {
        let response = self
            .client
            .post(format!("http://{ip}/rpc/{method}"))
            .json(&params)
            .send()?
            .error_for_status()?;
        let mut body = Vec::new();
        response.take(8193).read_to_end(&mut body)?;
        ensure!(body.len() <= 8192, "Unexpected outlet reply size");
        let reply: Value = serde_json::from_slice(&body)?;
        ensure!(
            reply.is_object() && reply.get("error").is_none() && reply.get("code").is_none(),
            "Outlet refused {method}"
        );
        Ok(reply)
    }
    fn verify(&self, plug: &Plug, ip: Ipv4Addr) -> Result<()> {
        ensure!(
            ip.is_private() && self.lan.permits(IpAddr::V4(ip)),
            "Outlet is outside the capture LAN"
        );
        let info = self.rpc(ip, "Shelly.GetDeviceInfo", json!({}))?;
        ensure!(
            info["id"] == plug.id && info["model"] == "S4PL-00116US" && info["gen"] == 4,
            "Outlet identity mismatch"
        );
        Ok(())
    }
    fn address(&self, device: Outlet) -> Result<Ipv4Addr> {
        let plug = match device {
            Outlet::Light => &self.config.light,
            Outlet::Camera => &self.config.camera,
        };
        if let Some(ip) = plug.ip
            && self.verify(plug, ip).is_ok()
        {
            return Ok(ip);
        }
        let name = format!("{}.local", plug.id);
        if let Ok(addrs) = (name.as_str(), 80).to_socket_addrs() {
            for a in addrs {
                if let IpAddr::V4(ip) = a.ip()
                    && Some(ip) != plug.ip
                    && self.verify(plug, ip).is_ok()
                {
                    return Ok(ip);
                }
            }
        }
        bail!("Could not verify the configured {device:?} Shelly on the LAN")
    }
    fn reading(&self, ip: Ipv4Addr) -> Result<Value> {
        let value = self.rpc(ip, "Switch.GetStatus", json!({"id":0}))?;
        let on = value["output"]
            .as_bool()
            .context("Missing relay readback")?;
        let watts = value["apower"].as_f64().context("Missing power reading")?;
        ensure!(
            value["id"] == 0 && watts.is_finite(),
            "Invalid switch status"
        );
        let mut reading = json!({"on":on,"watts":watts,"errors":value["errors"]});
        // C5 step 3: the voltage, where the plug reports it (an added field).
        if let Some(volts) = value["voltage"].as_f64().filter(|v| v.is_finite()) {
            reading["voltage"] = json!(volts);
        }
        Ok(reading)
    }
    fn publish(&self, device: Outlet, result: &Result<Value>) {
        let value = match result {
            Ok(v) => v.clone(),
            Err(e) => json!({"error":format!("{e:#}")}),
        };
        if device == Outlet::Camera {
            let on = result.as_ref().ok().and_then(|v| v["on"].as_bool());
            self.camera_on.lock().unwrap().read(on, Instant::now());
        }
        self.readings.lock().unwrap()[if device == Outlet::Light { 0 } else { 1 }] =
            Some((Instant::now(), value));
    }
    pub fn read(&self, device: Outlet) -> Result<Value> {
        let _guard = self.operation.lock().unwrap();
        let result = self.address(device).and_then(|ip| self.reading(ip));
        self.publish(device, &result);
        result
    }
    pub fn set(&self, device: Outlet, on: bool) -> Result<Value> {
        let _guard = self.operation.lock().unwrap();
        let result = (|| {
            let ip = self.address(device)?;
            let before = self.reading(ip)?;
            if on {
                ensure!(
                    before["errors"].as_array().is_none_or(Vec::is_empty),
                    "{device:?} plug reports a protection fault"
                );
            }
            if before["on"] == on {
                return Ok((before, false));
            }
            // A lost write response may already have switched the outlet. Read back without replay.
            let sent = self.rpc(ip, "Switch.Set", json!({"id":0,"on":on}));
            let after = self.reading(ip)?;
            if after["on"] != on {
                sent?;
                bail!("{device:?} outlet did not confirm the requested state");
            }
            Ok((after, true))
        })();
        if device == Outlet::Light {
            let mut since = self.light_since.lock().unwrap();
            match &result {
                Ok((_, true)) if on => *since = Some(Instant::now()),
                Ok(_) if !on => *since = None,
                _ => {}
            }
        }
        let result = result.map(|(reading, _)| reading);
        self.publish(device, &result);
        result
    }
}

#[cfg(test)]
#[path = "power-fixture.rs"]
pub(crate) mod fixture;

#[cfg(test)]
mod tests {
    use super::*;

    /// C5 step 3: the lamp's record is read from what the controller holds
    /// and sends no request; the light's time on and the plug's voltage
    /// are added to the status. Control first: before any reading the
    /// record has no power and no time on.
    #[test]
    fn the_lamp_record_reads_no_plug() {
        let plugs = fixture::Plugs::start();
        let rig = &plugs.rig;
        let none = rig.lamp_record();
        assert_eq!(none["watts"], Value::Null);
        assert_eq!(none["on_for_s"], Value::Null);
        assert!(plugs.requests().is_empty(), "{:?}", plugs.requests());
        rig.set(Outlet::Light, true).unwrap();
        let sent = plugs.requests();
        assert_eq!(
            sent.iter()
                .map(|r| r.split(' ').next().unwrap())
                .collect::<Vec<_>>(),
            [
                "Shelly.GetDeviceInfo",
                "Switch.GetStatus",
                "Switch.Set",
                "Switch.GetStatus"
            ]
        );
        let record = rig.lamp_record();
        let status = rig.status();
        assert_eq!(plugs.requests(), sent, "no request for the record");
        assert_eq!(record["watts"], fixture::LIGHT_WATTS);
        assert_eq!(record["voltage"], fixture::VOLTS);
        assert!(record["on_for_s"].as_f64().is_some_and(|s| s < 5.0));
        assert!(record["reading_age_s"].as_f64().is_some_and(|s| s < 5.0));
        assert_eq!(status["light"]["on_for_s"], 0);
        assert_eq!(status["light"]["voltage"], fixture::VOLTS);
        // Switched off: no time on, in the record or the status.
        rig.set(Outlet::Light, false).unwrap();
        assert_eq!(rig.lamp_record()["on_for_s"], Value::Null);
        assert!(rig.status()["light"].get("on_for_s").is_none());
        assert_eq!(rig.lamp_record()["watts"], 0.0);
    }

    /// Survey 2026-12-05 B1: the camera's age runs from the first on reading,
    /// is known only after an off reading, and survives readings that fail.
    #[test]
    fn the_camera_age_runs_from_its_first_on_reading() {
        let t0 = Instant::now();
        let mut c = CameraOn::default();
        c.read(None, t0);
        assert!(c.since.is_none());
        c.read(Some(true), t0);
        assert_eq!((c.since, c.known), (Some(t0), false));
        let t1 = t0 + Duration::from_secs(60);
        c.read(Some(true), t1);
        c.read(None, t1);
        assert_eq!(c.since, Some(t0), "on and failed readings keep the age");
        c.read(Some(false), t1);
        assert!(c.since.is_none());
        let t2 = t1 + Duration::from_secs(600);
        c.read(Some(true), t2);
        assert_eq!((c.since, c.known), (Some(t2), true));
    }
    use axum::{Json, Router, http::StatusCode, routing::post};
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

    // Route a private, numeric test address into a loopback fixture. No real
    // home network or DNS answer can receive a write in this test.
    #[test]
    fn lost_set_ack_is_read_back_once_and_wrong_identity_cannot_switch() {
        let camera_id = "shellyplugusg4-001122334455";
        let ip = Some(Ipv4Addr::new(10, 42, 17, 22));
        let camera = Plug {
            id: camera_id.into(),
            ip,
        };
        let light = Plug {
            id: "shellyplugusg4-000000000000".into(),
            ip: Some(Ipv4Addr::new(10, 42, 17, 23)),
        };
        let writes = Arc::new(AtomicUsize::new(0));
        let observed = writes.clone();
        let enabled = Arc::new(AtomicBool::new(false));
        let status = enabled.clone();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        let address = listener.local_addr().unwrap();
        let (stop, done) = tokio::sync::oneshot::channel::<()>();
        let server = thread::spawn(move || {
            tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .unwrap()
                .block_on(async move {
                    let app = Router::new()
                        .route(
                            "/rpc/Shelly.GetDeviceInfo",
                            post(move || async move {
                                Json(json!({"id":camera_id,"model":"S4PL-00116US","gen":4}))
                            }),
                        )
                        .route(
                            "/rpc/Switch.GetStatus",
                            post(move || {
                                let on = status.load(Ordering::SeqCst);
                                async move { Json(json!({"id":0,"output":on,"apower":0.0})) }
                            }),
                        )
                        .route(
                            "/rpc/Switch.Set",
                            post(move |Json(p): Json<Value>| {
                                observed.fetch_add(1, Ordering::SeqCst);
                                enabled.store(p["on"].as_bool().unwrap(), Ordering::SeqCst);
                                async { StatusCode::BAD_GATEWAY }
                            }),
                        );
                    axum::serve(tokio::net::TcpListener::from_std(listener).unwrap(), app)
                        .with_graceful_shutdown(async {
                            let _ = done.await;
                        })
                        .await
                        .unwrap();
                });
        });
        let rig = RigPower {
            warmup: AtomicU32::new(1),
            config: PowerConfig {
                light,
                camera,
                warmup_seconds: 1,
            },
            lan: Lan::parse("10.42.17.0/24").unwrap(),
            client: Client::builder()
                .proxy(reqwest::Proxy::all(format!("http://{address}")).unwrap())
                .retry(reqwest::retry::never())
                .build()
                .unwrap(),
            usb: Arc::new(|_| Ok(0)),
            operation: Mutex::new(()),
            readings: Mutex::new([None, None]),
            light_since: Mutex::new(None),
            camera_on: Mutex::new(CameraOn::default()),
        };
        assert!(rig.camera_on_for().is_none());
        assert_eq!(rig.set(Outlet::Camera, true).unwrap()["on"], true);
        // Found on: an age from this controller's first reading, not known.
        let (_, known) = rig.camera_on_for().unwrap();
        assert!(!known);
        assert_eq!(rig.status()["camera"]["on_for_known"], false);
        assert_eq!(rig.set(Outlet::Camera, true).unwrap()["on"], true);
        // Q3: the camera's outlet starts no light timer.
        assert!(rig.light_on_for().is_none());
        assert!(rig.set(Outlet::Light, false).is_err());
        // A refused switch leaves the light's timer as it was.
        assert!(rig.light_on_for().is_none());
        *rig.light_since.lock().unwrap() = Some(Instant::now() - Duration::from_secs(90));
        assert!(rig.light_on_for().unwrap() >= Duration::from_secs(90));
        assert_eq!(writes.load(Ordering::SeqCst), 1);
        drop(rig);
        let _ = stop.send(());
        server.join().unwrap();
    }
}
