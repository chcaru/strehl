"""Shared RAW helpers for the improvement-opportunities analyses.

Decodes with rawpy (copying inside the context, AGENTS rule) and returns the visible CFA as
float32 DN above black, with the per-site clip mask from the RAW container's own top.
"""
import os
import pathlib
import subprocess

import numpy as np
import rawpy

ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
PIN = 16383  # the A7CR's container top (setup-page results R3: linear to the clip at 16383)


def load(path):
    """-> dict(cfa float32 DN over black, clip bool, pattern 2x2 of 'RGBG' indices, colours)."""
    with rawpy.imread(str(path)) as raw:
        img = raw.raw_image_visible.copy()
        black = np.array(raw.black_level_per_channel, dtype=np.float32)
        pattern = raw.raw_pattern.copy()
        colours = raw.color_desc.decode()
        wb = np.array(raw.camera_whitebalance, dtype=np.float32)
    cfa = img.astype(np.float32)
    for y in (0, 1):
        for x in (0, 1):
            cfa[y::2, x::2] -= black[pattern[y, x]]
    return {'cfa': cfa, 'clip': img >= PIN - 64, 'pattern': pattern, 'colours': colours, 'wb': wb,
            'black': black, 'raw_max': int(img.max())}


def planes(d):
    """-> dict colour letter -> half-resolution plane (greens as G1, G2)."""
    out = {}
    g = 0
    for y in (0, 1):
        for x in (0, 1):
            c = d['colours'][d['pattern'][y, x]]
            if c == 'G':
                g += 1
                c = 'G%d' % g
            out[c] = d['cfa'][y::2, x::2]
    return out


def clip_planes(d):
    out = {}
    g = 0
    for y in (0, 1):
        for x in (0, 1):
            c = d['colours'][d['pattern'][y, x]]
            if c == 'G':
                g += 1
                c = 'G%d' % g
            out[c] = d['clip'][y::2, x::2]
    return out


def restore(straw, out_dir):
    """Restore one archived RAW (.ARW.straw) into out_dir; returns the ARW path."""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(ARCHIVE), 'restore', str(straw), '--output-dir', str(out_dir)], check=True, capture_output=True)
    return out_dir / pathlib.Path(straw).name[:-len('.straw')]
