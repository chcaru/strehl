//! The Relief operator alone, for checks against the research round's
//! `llf.py` (lane relief).
//!
//! usage: relief-llf <width> <height> <l.f32> <matte.u8> <beta> <pivot> <out.f32>
use anyhow::Result;

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (w, h): (usize, usize) = (a[0].parse()?, a[1].parse()?);
    let l: Vec<f32> = std::fs::read(&a[2])?
        .as_chunks::<4>()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect();
    let matte: Vec<bool> = std::fs::read(&a[3])?.iter().map(|b| *b != 0).collect();
    let out = strehl_edit::relief_llf(w, h, l, &matte, a[4].parse()?, a[5].parse()?)?;
    let bytes: Vec<u8> = out.iter().flat_map(|v| v.to_le_bytes()).collect();
    std::fs::write(&a[6], bytes)?;
    Ok(())
}
