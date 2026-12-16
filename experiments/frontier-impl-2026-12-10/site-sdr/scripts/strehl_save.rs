// Lane site-sdr round 3: Strehl's save of its history, as workspace-history.rs does it: write a
// temporary file, then std::fs::rename over the history. Built with rustc alone (the toolchain
// candidate 10 was built with). Prints "renamed" or "FAILED <error>" and exits 0 or 1.
//
//   strehl_save <history> <text>
use std::io::Write;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = std::path::Path::new(&args[1]);
    let temporary = path.with_extension("pending");
    let mut file = std::fs::File::create(&temporary).expect("temporary");
    file.write_all(args[2].as_bytes()).expect("write");
    file.sync_all().expect("sync");
    drop(file);
    match std::fs::rename(&temporary, path) {
        Ok(()) => println!("renamed"),
        Err(error) => {
            let _ = std::fs::remove_file(&temporary);
            println!("FAILED {error}");
            std::process::exit(1);
        }
    }
}
