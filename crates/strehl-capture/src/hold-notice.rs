//! Session-hold round 2 (the root's decision 1): a hidden top-level window,
//! owned by the desktop's hold agent on a thread of its own, that hears
//! Windows say it is going to sleep (`WM_POWERBROADCAST`, `PBT_APMSUSPEND`),
//! waking, or ending the session (`WM_QUERYENDSESSION`, `WM_ENDSESSION`).
//! The agent then gives back every hold this desktop has applied. A hidden
//! top-level window (not a message-only one, which hears no broadcast) is
//! told whether the desktop's own window is open, hidden or closed.
//!
//! For a session end the release is waited for: in `WM_QUERYENDSESSION` at
//! most [`super::QUERY_END_WAIT`], the rest in `WM_ENDSESSION`, never longer
//! than the holds' own time limit from the notice, with a plain reason
//! registered (`ShutdownBlockReasonCreate`) while it runs. A sleep cannot be
//! held off: [`super::SLEEP_WAIT`] at most, and the wake finishes the rest.
use super::{PowerNotice, Shared};
use std::{
    collections::HashMap,
    ffi::c_void,
    sync::{Mutex, OnceLock, Weak, mpsc},
    thread,
    time::Duration,
};

type Hwnd = *mut c_void;
type WndProc = unsafe extern "system" fn(Hwnd, u32, usize, isize) -> isize;

#[repr(C)]
struct WndClassExW {
    cb_size: u32,
    style: u32,
    wnd_proc: Option<WndProc>,
    cls_extra: i32,
    wnd_extra: i32,
    instance: *mut c_void,
    icon: *mut c_void,
    cursor: *mut c_void,
    background: *mut c_void,
    menu_name: *const u16,
    class_name: *const u16,
    icon_sm: *mut c_void,
}
#[repr(C)]
struct Msg {
    hwnd: Hwnd,
    message: u32,
    wparam: usize,
    lparam: isize,
    time: u32,
    pt: [i32; 2],
    private: u32,
}

#[link(name = "user32")]
unsafe extern "system" {
    fn RegisterClassExW(class: *const WndClassExW) -> u16;
    fn CreateWindowExW(
        ex_style: u32,
        class: *const u16,
        title: *const u16,
        style: u32,
        x: i32,
        y: i32,
        w: i32,
        h: i32,
        parent: Hwnd,
        menu: *mut c_void,
        instance: *mut c_void,
        param: *mut c_void,
    ) -> Hwnd;
    fn DefWindowProcW(hwnd: Hwnd, msg: u32, wparam: usize, lparam: isize) -> isize;
    fn GetMessageW(msg: *mut Msg, hwnd: Hwnd, min: u32, max: u32) -> i32;
    fn TranslateMessage(msg: *const Msg) -> i32;
    fn DispatchMessageW(msg: *const Msg) -> isize;
    fn PostMessageW(hwnd: Hwnd, msg: u32, wparam: usize, lparam: isize) -> i32;
    fn DestroyWindow(hwnd: Hwnd) -> i32;
    fn PostQuitMessage(code: i32);
    fn ShutdownBlockReasonCreate(hwnd: Hwnd, reason: *const u16) -> i32;
    fn ShutdownBlockReasonDestroy(hwnd: Hwnd) -> i32;
}
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetModuleHandleW(name: *const u16) -> *mut c_void;
}

const WM_DESTROY: u32 = 0x0002;
const WM_CLOSE: u32 = 0x0010;
const WM_QUERYENDSESSION: u32 = 0x0011;
const WM_ENDSESSION: u32 = 0x0016;
const WM_POWERBROADCAST: u32 = 0x0218;
const PBT_APMSUSPEND: usize = 0x0004;
const PBT_APMRESUMESUSPEND: usize = 0x0007;
const PBT_APMRESUMEAUTOMATIC: usize = 0x0012;
const WS_EX_TOOLWINDOW: u32 = 0x0000_0080;
/// The window's class: a test finds the agent's window by it and its
/// process id, and delivers a notice to that window only.
pub const CLASS: &str = "StrehlHoldNotice";

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(std::iter::once(0)).collect()
}
/// Each window's agent, by its handle.
fn agents() -> &'static Mutex<HashMap<usize, Weak<Shared>>> {
    static AGENTS: OnceLock<Mutex<HashMap<usize, Weak<Shared>>>> = OnceLock::new();
    AGENTS.get_or_init(|| Mutex::new(HashMap::new()))
}
fn class() -> bool {
    static REGISTERED: OnceLock<bool> = OnceLock::new();
    *REGISTERED.get_or_init(|| {
        let name = wide(CLASS);
        let wc = WndClassExW {
            cb_size: std::mem::size_of::<WndClassExW>() as u32,
            style: 0,
            wnd_proc: Some(proc),
            cls_extra: 0,
            wnd_extra: 0,
            instance: unsafe { GetModuleHandleW(std::ptr::null()) },
            icon: std::ptr::null_mut(),
            cursor: std::ptr::null_mut(),
            background: std::ptr::null_mut(),
            menu_name: std::ptr::null(),
            class_name: name.as_ptr(),
            icon_sm: std::ptr::null_mut(),
        };
        // The class keeps its name: registered once for the process.
        let atom = unsafe { RegisterClassExW(&wc) };
        std::mem::forget(name);
        atom != 0
    })
}

unsafe extern "system" fn proc(hwnd: Hwnd, msg: u32, wparam: usize, lparam: isize) -> isize {
    let agent = || {
        agents()
            .lock()
            .unwrap()
            .get(&(hwnd as usize))
            .and_then(Weak::upgrade)
    };
    match msg {
        WM_POWERBROADCAST => {
            let n = match wparam {
                PBT_APMSUSPEND => Some(PowerNotice::Suspend),
                PBT_APMRESUMESUSPEND | PBT_APMRESUMEAUTOMATIC => Some(PowerNotice::Resume),
                _ => None,
            };
            if let (Some(n), Some(shared)) = (n, agent()) {
                super::on_notice(&shared, n);
            }
            1
        }
        WM_QUERYENDSESSION => {
            if let Some(shared) = agent() {
                let mut held: Vec<String> = shared.held.lock().unwrap().keys().cloned().collect();
                // Review of session-hold, round 2: one being released now too.
                for name in shared.leaving.lock().unwrap().keys() {
                    if !held.contains(name) {
                        held.push(name.clone());
                    }
                }
                if !held.is_empty() {
                    // Shown by Windows beside this program while it waits.
                    let reason = wide(&format!(
                        "Strehl is giving back {} before Windows ends the session",
                        held.join(", ")
                    ));
                    unsafe { ShutdownBlockReasonCreate(hwnd, reason.as_ptr()) };
                }
                super::on_notice(&shared, PowerNotice::QueryEndSession);
            }
            // The session may end: what this desktop held is given back, or
            // being given back in `WM_ENDSESSION`.
            1
        }
        WM_ENDSESSION => {
            if let Some(shared) = agent() {
                super::on_notice(
                    &shared,
                    PowerNotice::EndSession {
                        ending: wparam != 0,
                    },
                );
            }
            unsafe { ShutdownBlockReasonDestroy(hwnd) };
            0
        }
        WM_CLOSE => {
            unsafe { DestroyWindow(hwnd) };
            0
        }
        WM_DESTROY => {
            agents().lock().unwrap().remove(&(hwnd as usize));
            unsafe { PostQuitMessage(0) };
            0
        }
        _ => unsafe { DefWindowProcW(hwnd, msg, wparam, lparam) },
    }
}

/// The agent's window; closed when the agent goes.
pub struct Window {
    hwnd: usize,
}
impl Window {
    /// Opens it on a thread of its own; `None` if Windows would not (the
    /// agent then works as before, without the notices).
    pub fn start(shared: Weak<Shared>) -> Option<Self> {
        let (tx, rx) = mpsc::channel::<usize>();
        thread::Builder::new()
            .name("desktop-hold-notices".into())
            .spawn(move || {
                if !class() {
                    let _ = tx.send(0);
                    return;
                }
                let (name, title) = (wide(CLASS), wide("Strehl holds"));
                let hwnd = unsafe {
                    CreateWindowExW(
                        WS_EX_TOOLWINDOW,
                        name.as_ptr(),
                        title.as_ptr(),
                        0,
                        0,
                        0,
                        0,
                        0,
                        std::ptr::null_mut(),
                        std::ptr::null_mut(),
                        GetModuleHandleW(std::ptr::null()),
                        std::ptr::null_mut(),
                    )
                };
                if hwnd.is_null() {
                    let _ = tx.send(0);
                    return;
                }
                agents().lock().unwrap().insert(hwnd as usize, shared);
                let _ = tx.send(hwnd as usize);
                let mut msg = Msg {
                    hwnd: std::ptr::null_mut(),
                    message: 0,
                    wparam: 0,
                    lparam: 0,
                    time: 0,
                    pt: [0, 0],
                    private: 0,
                };
                while unsafe { GetMessageW(&mut msg, std::ptr::null_mut(), 0, 0) } > 0 {
                    unsafe {
                        TranslateMessage(&msg);
                        DispatchMessageW(&msg);
                    }
                }
            })
            .ok()?;
        let hwnd = rx.recv_timeout(Duration::from_secs(5)).ok()?;
        (hwnd != 0).then_some(Self { hwnd })
    }
}
impl Drop for Window {
    fn drop(&mut self) {
        unsafe { PostMessageW(self.hwnd as Hwnd, WM_CLOSE, 0, 0) };
    }
}
