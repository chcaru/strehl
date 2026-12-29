// ---- the reader's, round five: the row at the file, asked of the lock alone.
#[test]
fn r5_the_row() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let open = || OpenOptions::new().read(true).write(true).open(&path).unwrap();
    let rounds: usize = std::env::var("R5_ROUNDS").ok().and_then(|v| v.parse().ok()).unwrap_or(20);
    let (mut wrong, mut late) = (0, 0);
    for round in 0..rounds {
        let held = open();
        held.lock().unwrap();
        let came = std::sync::Mutex::new(Vec::new());
        // The files are open before anybody asks, and each says when it is about to ask.
        let files: Vec<File> = (0..6).map(|_| open()).collect();
        let asked = std::sync::Mutex::new(Vec::new());
        std::thread::scope(|all| {
            for (i, file) in files.into_iter().enumerate() {
                let (came, asked, path) = (&came, &asked, &path);
                all.spawn(move || {
                    asked.lock().unwrap().push(i);
                    match i % 3 { 2 => locked_to_read(&file, path).unwrap(), _ => locked(&file, path).unwrap() }
                    came.lock().unwrap().push(i);
                    drop(file);
                });
                while asked.lock().unwrap().len() <= i { std::thread::yield_now(); }
                std::thread::sleep(Duration::from_millis(150));
            }
            drop(held);
        });
        let came = came.into_inner().unwrap();
        if came != [0, 1, 2, 3, 4, 5] { wrong += 1; println!("R5 round {round}: {came:?}"); }
        late += usize::from(came.len() != 6);
    }
    println!("R5 the row: {rounds} rounds of six who ask 150 ms apart, {wrong} in another order, {late} incomplete");
}
/// One who gave up has left nothing: its thread lets go, and the next has the file at once.
#[test]
fn r5_who_gave_up() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let path = history_path(&photo.edits());
    let open = || OpenOptions::new().read(true).write(true).open(&path).unwrap();
    let stuck = open();
    stuck.lock().unwrap();
    for _ in 0..20 { let f = open(); assert!(locked_unless_stuck(&f, &path, Duration::from_millis(50)).is_err()); }
    drop(stuck);
    let begun = std::time::Instant::now();
    let f = open();
    locked(&f, &path).unwrap();
    println!("R5 twenty gave up; the next had the file after {} ms", begun.elapsed().as_millis());
    drop(f);
    // A row of readers that nobody ever writes behind: is a writer at its end told that somebody is stuck?
    let stop = std::sync::atomic::AtomicBool::new(false);
    std::thread::scope(|all| {
        for _ in 0..12 { all.spawn(|| while !stop.load(std::sync::atomic::Ordering::Relaxed) { let f = File::open(&path).unwrap(); locked_to_read(&f, &path).unwrap(); std::thread::sleep(Duration::from_millis(100)); }); }
        std::thread::sleep(Duration::from_millis(500));
        let f = open();
        let (begun, got) = (std::time::Instant::now(), locked_unless_stuck(&f, &path, Duration::from_millis(800)));
        println!("R5 behind twelve slow readers (1.2 s of reading in the row, given up after 0.8 s without a change): {:?} after {} ms", got.map_err(|e| e.to_string()), begun.elapsed().as_millis());
        stop.store(true, std::sync::atomic::Ordering::Relaxed);
    });
}
