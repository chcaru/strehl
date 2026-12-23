#![no_std]
#![forbid(unsafe_code)]
pub fn a(x: f32) -> f32 { x.sqrt() }
pub fn b(x: f32) -> f32 { x.ln() + x.exp() + x.powf(0.5) }
