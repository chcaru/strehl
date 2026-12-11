//! Debug builds only (camera-safe): the demo host with simulated studio
//! plugs, for process-level checks of what the host does with the camera's
//! power. Chosen by `--demo` with a `power` section in the configuration and
//! [`crate::power::TEST_PLUG_PROXY_ENV`] set to a loopback plug fixture; a
//! release build has none of this, and its `--demo` never has plugs.
//!
//! The simulated camera supports verified standby, is on USB while its plug
//! reads on (and it is not in standby since), and stops answering while the
//! file named by [`WEDGE_ENV`] exists (the fixture removes it when the
//! camera's plug is switched off: only a power cut resets it).
use crate::{
    backend::{Camera, Demo, Preview},
    power::UsbCount,
};
use anyhow::{Result, bail};
use serde_json::{Value, json};
use std::{
    path::PathBuf,
    sync::{Arc, Mutex},
    thread,
    time::{Duration, Instant},
};

/// A file: while it exists the simulated camera answers nothing.
pub const WEDGE_ENV: &str = "STREHL_TEST_CAMERA_WEDGE";
/// How long a simulated capture takes, ms (its RAW's download included).
pub const CAPTURE_MS_ENV: &str = "STREHL_TEST_CAPTURE_MS";

/// Whether the demo host is asked for simulated plugs.
pub fn enabled() -> bool {
    std::env::var_os(crate::power::TEST_PLUG_PROXY_ENV).is_some()
}

type Factory = Box<dyn Fn() -> Result<Box<dyn Camera>> + Send>;

/// The camera factory and the USB count for the demo host with plugs.
pub fn parts() -> (Factory, UsbCount) {
    let standby: Arc<Mutex<Option<Instant>>> = Arc::new(Mutex::new(None));
    let wedge = std::env::var_os(WEDGE_ENV).map(PathBuf::from);
    let capture_ms = std::env::var(CAPTURE_MS_ENV)
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(120);
    let s = standby.clone();
    let usb: UsbCount = Arc::new(move |rig| {
        Ok(match rig.camera_on_since() {
            None => 0,
            Some(since) => usize::from(!s.lock().unwrap().is_some_and(|t| t >= since)),
        })
    });
    let factory: Factory = Box::new(move || {
        Ok(Box::new(DemoRig {
            demo: Demo {
                delay_ms: capture_ms,
                ..Demo::default()
            },
            wedge: wedge.clone(),
            standby: standby.clone(),
        }))
    });
    (factory, usb)
}

struct DemoRig {
    demo: Demo,
    wedge: Option<PathBuf>,
    standby: Arc<Mutex<Option<Instant>>>,
}
impl DemoRig {
    fn answer(&self) -> Result<()> {
        // The fixture marks the camera's plug off beside the wedge file.
        if self
            .wedge
            .as_ref()
            .is_some_and(|w| w.with_extension("off").exists())
        {
            bail!(
                "Connect exactly one ILCE-7CR in USB Remote Shoot; found 0 (simulated: its plug is off)"
            );
        }
        if self.wedge.as_ref().is_some_and(|w| w.exists()) {
            bail!("USB write failed: -7, 0 bytes (simulated: the camera stopped answering)");
        }
        Ok(())
    }
}
impl Camera for DemoRig {
    fn identity(&self) -> Value {
        let mut v = self.demo.identity();
        v["hello"] = json!({"power_off_protocol": 1});
        v
    }
    fn status(&mut self) -> Result<Value> {
        self.answer()?;
        self.demo.status()
    }
    fn configure(&mut self) -> Result<()> {
        self.answer()?;
        self.demo.configure()
    }
    fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<()> {
        self.answer()?;
        self.demo.set_exposure(iso, shutter)
    }
    fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
        self.answer()?;
        self.demo.focus(target, settle_ms)
    }
    fn capture(&mut self, timeout_s: u32) -> Result<Value> {
        self.answer()?;
        let reply = self.demo.capture(timeout_s)?;
        // A camera that stops answering during the download.
        self.answer()?;
        Ok(reply)
    }
    fn preview(&mut self) -> Result<Preview> {
        self.answer()?;
        self.demo.preview()
    }
    fn magnify(&mut self, ratio: u32, x: u16, y: u16) -> Result<()> {
        self.answer()?;
        self.demo.magnify(ratio, x, y)
    }
    fn disconnect(&mut self) -> Result<Value> {
        self.demo.disconnect()
    }
    fn standby(&mut self) -> Result<()> {
        self.answer()?;
        // The simulated camera leaves USB a moment after its standby.
        thread::sleep(Duration::from_millis(50));
        *self.standby.lock().unwrap() = Some(Instant::now());
        Ok(())
    }
}
