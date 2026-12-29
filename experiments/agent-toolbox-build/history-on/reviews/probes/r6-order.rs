// ---- the reader's, round five, second part: who asks, when, and who is served. Each hand names the file in its own way
// (`dir\.\.\name`), so that the stamp made just before the system is asked says whose it is.
pub(super) static R6: std::sync::Mutex<Vec<(usize, u32, std::time::Instant)>> = std::sync::Mutex::new(Vec::new());
pub(super) fn r6_asks(path: &Path) {
    #[cfg(windows)]
    let thread = unsafe { windows_sys::Win32::System::Threading::GetCurrentThreadId() };
    let text = path.to_string_lossy();
    let hand = text.split('\\').filter(|part| *part == ".").count();
    if hand == 0 { return; }
    let mut all = R6.lock().unwrap();
    all.push((hand, thread, std::time::Instant::now()));
}
fn r6_number(name: &str, or: usize) -> usize { std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(or) }
/// R6_ROUNDS rounds of five who ask while somebody has the file. R6_PAUSE: so many ms between them, as in the author's second
/// form; without it the next begins when Windows says that the one before waits. R6_BARGE: so many more who try and try.
#[test]
fn r6_who_is_served() {
    let (rounds, pause, barge) = (r6_number("R6_ROUNDS", 200), std::env::var("R6_PAUSE").ok().and_then(|v| v.parse::<u64>().ok()), r6_number("R6_BARGE", 0));
    let settle = r6_number("R6_SETTLE_US", 0) as u64; // so long after Windows says that a request is open, for it to reach the row
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let (dir, name) = (path.parent().unwrap().to_string_lossy().into_owned(), path.file_name().unwrap().to_string_lossy().into_owned());
    let mut open = OpenOptions::new();
    open.read(true).write(true);
    let (mut not_begun_order, mut not_asked_order, mut most, mut asked_other, mut pushed_in, mut stall) = (0, 0, 0u128, 0, 0usize, 0u128);
    for round in 0..rounds {
        R6.lock().unwrap().clear();
        let held = open.open(&path).unwrap();
        let files: Vec<File> = (0..5).map(|_| open.open(&path).unwrap()).collect();
        let tries: Vec<File> = (0..barge).map(|_| open.open(&path).unwrap()).collect();
        let had = std::sync::Mutex::new(Vec::new());
        let (left, before) = (std::sync::atomic::AtomicUsize::new(5), std::sync::atomic::AtomicUsize::new(0));
        held.lock().unwrap();
        std::thread::scope(|all| {
            for (hand, file) in files.into_iter().enumerate() {
                let (had, left) = (&had, &left);
                let mine = PathBuf::from(format!("{dir}{}\\{name}", r"\.".repeat(hand + 1)));
                all.spawn(move || {
                    locked(&file, &mine).unwrap();
                    left.fetch_sub(1, std::sync::atomic::Ordering::SeqCst);
                    had.lock().unwrap().push(hand);
                    drop(file);
                });
                match pause {
                    Some(ms) => std::thread::sleep(Duration::from_millis(ms)),
                    None => loop {
                        let stands = R6.lock().unwrap().get(hand).map(|a| a.1);
                        if stands.is_some_and(waits_for_the_system) { if settle > 0 { std::thread::sleep(Duration::from_micros(settle)); } break; }
                        std::thread::yield_now();
                    },
                }
            }
            for file in tries {
                let (left, before) = (&left, &before);
                all.spawn(move || while left.load(std::sync::atomic::Ordering::SeqCst) > 0 {
                    if file.try_lock().is_ok() {
                        if left.load(std::sync::atomic::Ordering::SeqCst) > 0 { before.fetch_add(1, std::sync::atomic::Ordering::SeqCst); }
                        file.unlock().unwrap();
                    }
                });
            }
            if barge > 0 { std::thread::sleep(Duration::from_millis(2)); }
            held.unlock().unwrap();
        });
        pushed_in += before.into_inner();
        let (had, asks) = (had.into_inner().unwrap(), R6.lock().unwrap().clone());
        let hand = |a: &(usize, u32, std::time::Instant)| a.0 - 1;
        let asked: Vec<usize> = asks.iter().map(hand).collect();
        if asks.len() != 5 { println!("R6 round {round}: only {} asked, had {had:?}", asks.len()); continue; }
        for two in asks.windows(2) { stall = stall.max((two[1].2 - two[0].2).as_micros()); }
        if had != [0, 1, 2, 3, 4] { not_begun_order += 1; println!("R6 round {round}: had {had:?}, asked {asked:?}, us between {:?}", asks.windows(2).map(|t| (t[1].2 - t[0].2).as_micros()).collect::<Vec<_>>()); }
        if asked != [0, 1, 2, 3, 4] { asked_other += 1; }
        if had != asked {
            not_asked_order += 1;
            let at = |h: usize| asks.iter().find(|a| hand(a) == h).unwrap().2;
            for (i, &a) in had.iter().enumerate() { for &b in &had[i + 1..] { most = most.max(at(a).saturating_duration_since(at(b)).as_micros()); } }
        }
    }
    println!("R6 {rounds} rounds, pause {pause:?}, who try and try {barge}: had it in another order than they BEGAN {not_begun_order}; ASKED in another order than they began {asked_other}; had it in another order than they ASKED {not_asked_order}, by {most} us at the most; pushed in before the row was through {pushed_in} times; longest between two who ask {stall} us");
}
