//! Encode a raw yuv444p10le frame with the export's rav1e configuration.
//!
//! avif-encode-bench <in.yuv> <width> <height> <out.obu> <speed> <quantizer> <tiles> <threads>
//!
//! Mirrors `export_avif_job`: 10-bit 4:4:4, full range, still picture,
//! min_quantizer 0, Rec.2020 PQ colour description. Prints wall seconds and
//! payload bytes. Experiment: experiments/avif-encoder-2026-12-05.

use rav1e::prelude::*;
use std::{sync::Arc, time::Instant};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (input, w, h, out) = (
        &a[1],
        a[2].parse::<usize>().unwrap(),
        a[3].parse::<usize>().unwrap(),
        &a[4],
    );
    let (speed, quantizer, tiles, threads) = (
        a[5].parse::<u8>().unwrap(),
        a[6].parse::<usize>().unwrap(),
        a[7].parse::<usize>().unwrap(),
        a[8].parse::<usize>().unwrap(),
    );
    let raw = std::fs::read(input).unwrap();
    assert_eq!(raw.len(), w * h * 3 * 2, "input is not yuv444p10le {w}x{h}");
    let samples: Vec<u16> = raw
        .as_chunks::<2>()
        .0
        .iter()
        .map(|b| u16::from_le_bytes(*b))
        .collect();
    let mut config = EncoderConfig::with_speed_preset(speed);
    config.width = w;
    config.height = h;
    config.bit_depth = 10;
    config.chroma_sampling = ChromaSampling::Cs444;
    config.pixel_range = PixelRange::Full;
    config.still_picture = true;
    config.quantizer = quantizer;
    config.min_quantizer = 0;
    config.color_description = Some(ColorDescription {
        color_primaries: ColorPrimaries::BT2020,
        transfer_characteristics: TransferCharacteristics::SMPTE2084,
        matrix_coefficients: MatrixCoefficients::BT2020NCL,
    });
    config.tiles = tiles;
    let start = Instant::now();
    let mut ctx: Context<u16> = Config::new()
        .with_encoder_config(config)
        .with_threads(threads)
        .new_context()
        .unwrap();
    let mut frame = ctx.new_frame();
    for (c, plane) in frame.planes.iter_mut().enumerate() {
        let src = &samples[c * w * h..(c + 1) * w * h];
        let stride = plane.cfg.stride;
        let base = plane.cfg.yorigin * stride + plane.cfg.xorigin;
        for y in 0..h {
            plane.data[base + y * stride..base + y * stride + w]
                .copy_from_slice(&src[y * w..(y + 1) * w]);
        }
    }
    ctx.send_frame(Arc::new(frame)).unwrap();
    ctx.flush();
    // The packet is the AVIF item payload (sequence header + frame), which
    // ffmpeg's OBU demuxer reads as it reads an extracted export.
    let payload = loop {
        match ctx.receive_packet() {
            Ok(packet) => break packet.data,
            Err(EncoderStatus::Encoded) => continue,
            Err(status) => panic!("{status:?}"),
        }
    };
    let seconds = start.elapsed().as_secs_f64();
    std::fs::write(out, &payload).unwrap();
    println!(
        "rav1e speed={speed} q={quantizer} tiles={tiles} threads={threads} seconds={seconds:.2} bytes={}",
        payload.len()
    );
}
