//! C8 holds, the platform pieces (rework after the review of c8a): a clock
//! that does not jump with the wall clock, a program's processes kept so
//! that they die with the process that started them, and the watchdog
//! helper started outside the starter's job.
use std::process::{Child, Command};

/// Milliseconds on a clock that runs from this machine's boot, counts time
/// asleep, and is not moved by setting the wall clock: `GetTickCount64` on
/// Windows, `CLOCK_BOOTTIME` (`/proc/uptime`) on Linux. Elsewhere (macOS)
/// the wall clock, which a clock change can move.
///
/// Hold records keep their deadlines on this clock. A deadline is only
/// consulted while the record's owner lives, and a living owner means the
/// same boot, so the readings compare. After a restart every owner is gone
/// and its records are released on that ground alone.
pub fn boot_ms() -> u64 {
    #[cfg(windows)]
    {
        // SAFETY: no arguments; reads a counter.
        unsafe { win::GetTickCount64() }
    }
    #[cfg(target_os = "linux")]
    {
        std::fs::read_to_string("/proc/uptime")
            .ok()
            .and_then(|s| s.split_whitespace().next()?.parse::<f64>().ok())
            .map_or_else(|| crate::journal::now_ms() as u64, |s| (s * 1000.0) as u64)
    }
    #[cfg(not(any(windows, target_os = "linux")))]
    {
        crate::journal::now_ms() as u64
    }
}

/// A started program whose processes die with this one (review of c8a, R1:
/// a `hold` left running by an owner that died applied the hold after the
/// watchdog's release). On Windows, a job object that kills its processes
/// when its last handle closes: the program is started suspended, put in
/// the job, then let run, so nothing it starts escapes. On Linux, the
/// kernel kills the program when the thread that started it dies
/// (`PR_SET_PDEATHSIG`; its children are not covered, and systemd's control
/// group covers the service). Elsewhere nothing: the watchdog's wait covers
/// it (see `Record::applying_until_boot_ms`).
pub struct Contained {
    pub child: Child,
    #[cfg(windows)]
    job: Option<win::Job>,
}
impl Contained {
    /// Whether the program's processes die with this one.
    pub fn contained(&self) -> bool {
        #[cfg(windows)]
        {
            self.job.is_some()
        }
        #[cfg(target_os = "linux")]
        {
            true
        }
        #[cfg(not(any(windows, target_os = "linux")))]
        {
            false
        }
    }
    /// Kills the program and everything it started (its timeout).
    pub fn kill(&mut self) {
        #[cfg(windows)]
        if let Some(job) = &self.job {
            job.terminate();
        }
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
    /// The program ended by itself: what it left running in the background
    /// lives on, as it would on Unix.
    pub fn finished(&mut self) {
        #[cfg(windows)]
        if let Some(job) = self.job.take() {
            job.let_go();
        }
    }
}

/// Starts `command` contained (see [`Contained`]). `command` must not be
/// started suspended already.
pub fn spawn_contained(command: &mut Command) -> std::io::Result<Contained> {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(win::CREATE_NO_WINDOW | win::CREATE_SUSPENDED);
        let mut child = command.spawn()?;
        let job = win::Job::kill_on_close().and_then(|job| job.assign(&child).then_some(job));
        if !win::resume(child.id()) {
            let _ = child.kill();
            let _ = child.wait();
            return Err(std::io::Error::other("the program could not be started"));
        }
        Ok(Contained { child, job })
    }
    #[cfg(target_os = "linux")]
    {
        use std::os::unix::process::CommandExt;
        let parent = std::process::id() as i32;
        // SAFETY: only async-signal-safe calls between fork and exec.
        unsafe {
            command.pre_exec(move || {
                if linux::prctl(linux::PR_SET_PDEATHSIG, linux::SIGKILL) != 0 {
                    return Err(std::io::Error::last_os_error());
                }
                // The parent died before the line above: nothing would kill
                // this program with it.
                if linux::getppid() != parent {
                    return Err(std::io::Error::other("the parent is gone"));
                }
                Ok(())
            });
        }
        Ok(Contained {
            child: command.spawn()?,
        })
    }
    #[cfg(not(any(windows, target_os = "linux")))]
    {
        Ok(Contained {
            child: command.spawn()?,
        })
    }
}

/// Whether a started process belongs to any job (Windows; elsewhere never).
pub fn in_job(child: &Child) -> bool {
    #[cfg(windows)]
    {
        win::in_job(child)
    }
    #[cfg(not(windows))]
    {
        let _ = child;
        false
    }
}

/// Starts `argv` outside every job this process is in, through Windows'
/// own process creation service (WMI's `Win32_Process.Create`, asked by
/// PowerShell), for the watchdog helper when the starter's job forbids
/// breaking away (review of c8a: a helper inside a kill-on-close job died
/// with the host). The new process has the user's default environment and
/// no console. Returns its process id. Windows only.
#[cfg(windows)]
pub fn spawn_outside_jobs(argv: &[std::ffi::OsString]) -> anyhow::Result<u32> {
    use anyhow::{Context, ensure};
    use base64::Engine;
    use std::{os::windows::process::CommandExt, process::Stdio, time::Duration};
    let line = argv
        .iter()
        .map(|a| quote_windows(&a.to_string_lossy()))
        .collect::<Vec<_>>()
        .join(" ");
    let script = format!(
        "$ErrorActionPreference='Stop'; $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{CommandLine='{}'}}; if ($r.ReturnValue -ne 0) {{ exit 3 }}; Write-Output $r.ProcessId",
        line.replace('\'', "''")
    );
    let encoded = base64::engine::general_purpose::STANDARD.encode(
        script
            .encode_utf16()
            .flat_map(u16::to_le_bytes)
            .collect::<Vec<u8>>(),
    );
    let shell = std::env::var_os("SystemRoot")
        .map(|r| {
            std::path::PathBuf::from(r).join(r"System32\WindowsPowerShell\v1.0\powershell.exe")
        })
        .filter(|p| p.exists())
        .unwrap_or_else(|| "powershell.exe".into());
    let mut child = Command::new(shell)
        .args([
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-EncodedCommand",
        ])
        .arg(encoded)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .creation_flags(win::CREATE_NO_WINDOW)
        .spawn()
        .context("Start PowerShell")?;
    let end = std::time::Instant::now() + Duration::from_secs(30);
    let status = loop {
        if let Some(status) = child.try_wait()? {
            break status;
        }
        if std::time::Instant::now() >= end {
            let _ = child.kill();
            let _ = child.wait();
            anyhow::bail!("Windows did not start the hold watchdog in time");
        }
        std::thread::sleep(Duration::from_millis(25));
    };
    let mut out = String::new();
    if let Some(mut s) = child.stdout.take() {
        use std::io::Read;
        let _ = s.read_to_string(&mut out);
    }
    ensure!(
        status.success(),
        "Windows refused to start the hold watchdog"
    );
    out.trim()
        .parse()
        .context("Windows gave no process for the hold watchdog")
}

/// One argument as Windows programs parse their command line.
#[cfg_attr(not(windows), allow(dead_code))]
pub fn quote_windows(arg: &str) -> String {
    if !arg.is_empty() && !arg.contains([' ', '\t', '"']) {
        return arg.to_owned();
    }
    let mut out = String::from('"');
    let mut slashes = 0;
    for c in arg.chars() {
        match c {
            '\\' => slashes += 1,
            '"' => {
                out.extend(std::iter::repeat_n('\\', slashes * 2 + 1));
                out.push('"');
                slashes = 0;
            }
            _ => {
                out.extend(std::iter::repeat_n('\\', slashes));
                out.push(c);
                slashes = 0;
            }
        }
    }
    out.extend(std::iter::repeat_n('\\', slashes * 2));
    out.push('"');
    out
}

#[cfg(target_os = "linux")]
mod linux {
    use std::ffi::{c_int, c_ulong};
    pub const PR_SET_PDEATHSIG: c_int = 1;
    pub const SIGKILL: c_ulong = 9;
    unsafe extern "C" {
        pub fn prctl(option: c_int, arg2: c_ulong, ...) -> c_int;
        pub fn getppid() -> c_int;
    }
}

#[cfg(windows)]
mod win {
    use std::{ffi::c_void, os::windows::io::AsRawHandle, process::Child};
    type Handle = *mut c_void;
    pub const CREATE_SUSPENDED: u32 = 0x0000_0004;
    pub const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    const KILL_ON_JOB_CLOSE: u32 = 0x2000;
    const BREAKAWAY_OK: u32 = 0x0800;
    const EXTENDED_LIMIT_INFORMATION: i32 = 9;
    const SNAPSHOT_THREADS: u32 = 0x4;
    const THREAD_SUSPEND_RESUME: u32 = 0x2;

    #[repr(C)]
    #[derive(Default)]
    struct BasicLimit {
        per_process_user_time: i64,
        per_job_user_time: i64,
        limit_flags: u32,
        minimum_working_set: usize,
        maximum_working_set: usize,
        active_process_limit: u32,
        affinity: usize,
        priority_class: u32,
        scheduling_class: u32,
    }
    #[repr(C)]
    #[derive(Default)]
    struct ExtendedLimit {
        basic: BasicLimit,
        io: [u64; 6],
        process_memory_limit: usize,
        job_memory_limit: usize,
        peak_process_memory_used: usize,
        peak_job_memory_used: usize,
    }
    #[repr(C)]
    struct ThreadEntry {
        size: u32,
        usage: u32,
        thread_id: u32,
        owner_process_id: u32,
        base_priority: i32,
        delta_priority: i32,
        flags: u32,
    }
    #[link(name = "kernel32")]
    unsafe extern "system" {
        pub fn GetTickCount64() -> u64;
        fn CreateJobObjectW(attributes: *const c_void, name: *const u16) -> Handle;
        fn SetInformationJobObject(job: Handle, class: i32, info: *const c_void, len: u32) -> i32;
        fn AssignProcessToJobObject(job: Handle, process: Handle) -> i32;
        fn TerminateJobObject(job: Handle, code: u32) -> i32;
        fn CloseHandle(handle: Handle) -> i32;
        fn IsProcessInJob(process: Handle, job: Handle, result: *mut i32) -> i32;
        fn CreateToolhelp32Snapshot(flags: u32, process: u32) -> Handle;
        fn Thread32First(snapshot: Handle, entry: *mut ThreadEntry) -> i32;
        fn Thread32Next(snapshot: Handle, entry: *mut ThreadEntry) -> i32;
        fn OpenThread(access: u32, inherit: i32, thread: u32) -> Handle;
        fn ResumeThread(thread: Handle) -> u32;
    }

    /// A job object that kills its processes when its handle closes.
    pub struct Job(Handle);
    // SAFETY: a job handle may be used and closed from any thread.
    unsafe impl Send for Job {}
    impl Job {
        pub fn kill_on_close() -> Option<Self> {
            // SAFETY: plain calls with valid pointers; the handle is checked.
            unsafe {
                let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
                if job.is_null() {
                    return None;
                }
                let job = Self(job);
                // A process the program starts with an explicit request to
                // leave the job may leave it (second review of c8a: without
                // this a `hold` that detaches its helper that way failed to
                // start it); everything else dies with the owner, and the
                // watchdog's wait for a `hold` still covers what left.
                job.limit(KILL_ON_JOB_CLOSE | BREAKAWAY_OK).then_some(job)
            }
        }
        fn limit(&self, flags: u32) -> bool {
            let info = ExtendedLimit {
                basic: BasicLimit {
                    limit_flags: flags,
                    ..BasicLimit::default()
                },
                ..ExtendedLimit::default()
            };
            // SAFETY: `info` is the documented structure for this class.
            unsafe {
                SetInformationJobObject(
                    self.0,
                    EXTENDED_LIMIT_INFORMATION,
                    (&raw const info).cast(),
                    size_of::<ExtendedLimit>() as u32,
                ) != 0
            }
        }
        /// Puts `child` in the job (a nested job where it is in one
        /// already).
        pub fn assign(&self, child: &Child) -> bool {
            // SAFETY: the child's handle is open for as long as `child`.
            unsafe { AssignProcessToJobObject(self.0, child.as_raw_handle()) != 0 }
        }
        pub fn terminate(&self) {
            // SAFETY: a valid job handle.
            unsafe {
                TerminateJobObject(self.0, 1);
            }
        }
        /// Closes the job without killing what is left in it.
        pub fn let_go(self) {
            self.limit(0);
        }
    }
    impl Drop for Job {
        fn drop(&mut self) {
            // SAFETY: closed once; with KILL_ON_JOB_CLOSE set this kills
            // whatever is still in the job.
            unsafe {
                CloseHandle(self.0);
            }
        }
    }
    /// Resumes the threads of a process started suspended.
    pub fn resume(pid: u32) -> bool {
        // SAFETY: the snapshot and thread handles are checked and closed;
        // `entry` is the documented structure with its size set.
        unsafe {
            let snapshot = CreateToolhelp32Snapshot(SNAPSHOT_THREADS, 0);
            if snapshot.is_null() || snapshot as isize == -1 {
                return false;
            }
            let mut entry = ThreadEntry {
                size: size_of::<ThreadEntry>() as u32,
                usage: 0,
                thread_id: 0,
                owner_process_id: 0,
                base_priority: 0,
                delta_priority: 0,
                flags: 0,
            };
            let mut resumed = false;
            let mut more = Thread32First(snapshot, &mut entry) != 0;
            while more {
                if entry.owner_process_id == pid {
                    let thread = OpenThread(THREAD_SUSPEND_RESUME, 0, entry.thread_id);
                    if !thread.is_null() {
                        resumed |= ResumeThread(thread) != u32::MAX;
                        CloseHandle(thread);
                    }
                }
                more = Thread32Next(snapshot, &mut entry) != 0;
            }
            CloseHandle(snapshot);
            resumed
        }
    }
    pub fn in_job(child: &Child) -> bool {
        let mut result = 0;
        // SAFETY: the child's handle is open; a null job asks about any job.
        unsafe {
            IsProcessInJob(child.as_raw_handle(), std::ptr::null_mut(), &mut result) != 0
                && result != 0
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn arguments_are_quoted_as_windows_programs_read_them() {
        assert_eq!(quote_windows("plain"), "plain");
        assert_eq!(
            quote_windows(r"C:\Program Files\Strehl\Strehl.exe"),
            r#""C:\Program Files\Strehl\Strehl.exe""#
        );
        assert_eq!(quote_windows(r"C:\a b\"), r#""C:\a b\\""#);
        assert_eq!(quote_windows(r#"say "hi""#), r#""say \"hi\"""#);
        assert_eq!(quote_windows(""), r#""""#);
    }
    /// Linux (review of c8a, R1): a contained program is killed when the
    /// thread that started it ends (`PR_SET_PDEATHSIG` set between fork and
    /// exec). The process lives on here, so this is the mechanism without
    /// the owner's death; the owner dying ends every thread.
    #[cfg(target_os = "linux")]
    #[test]
    fn a_contained_program_dies_with_the_thread_that_started_it() {
        use std::os::unix::process::ExitStatusExt;
        let mut child = std::thread::spawn(|| {
            let started = spawn_contained(Command::new("sleep").arg("30")).unwrap();
            assert!(started.contained());
            started.child
        })
        .join()
        .unwrap();
        let end = std::time::Instant::now() + std::time::Duration::from_secs(10);
        let status = loop {
            if let Some(status) = child.try_wait().unwrap() {
                break status;
            }
            if std::time::Instant::now() >= end {
                let _ = child.kill();
                let _ = child.wait();
                panic!("the program outlived the thread that started it");
            }
            std::thread::sleep(std::time::Duration::from_millis(10));
        };
        assert_eq!(status.signal(), Some(9), "{status:?}");
    }
    #[test]
    fn the_boot_clock_moves_forward() {
        let a = boot_ms();
        std::thread::sleep(std::time::Duration::from_millis(30));
        assert!(boot_ms() >= a + 20);
    }
}
