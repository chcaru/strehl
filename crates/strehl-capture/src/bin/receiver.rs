use anyhow::Result;
use clap::Parser;
use std::path::PathBuf;

#[derive(Parser)]
#[command(about = "Strehl Capture LAN RAW receiver")]
struct Args {
    #[arg(long)]
    config: PathBuf,
    /// A desktop's hold records folder, swept once the receiver has its port
    /// (session-hold round 2): holds a stopped desktop left are given back.
    #[arg(long)]
    hold_records: Option<PathBuf>,
}
fn main() -> Result<()> {
    let args = Args::parse();
    strehl_capture::receiver_service::run_sweeping(args.config, args.hold_records)
}
