"""Capture-lane helpers: the stack's groups from its journal, and RAW decoding.

Decoding follows the project rule: rawpy, ``raw_image_visible`` copied inside the context, cropped to
the A7CR active area, black removed per site. Captures are read-only: an archived RAW is restored
into the lane's scratch folder, decoded, and the restored file deleted at once.
"""
import json
import os
import pathlib
import subprocess

import numpy as np
import rawpy

ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
SCRATCH = pathlib.Path(os.environ.get('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\audit-capture'))
CONTAINER_MAX = 16383
GAIN_DN_PER_E = 0.4040        # strehl-core profile.rs A7CR_MEASURED_GREEN_GAIN_DN_PER_E (ISO 100)
READ_DN = 1.334               # strehl-core profile.rs A7CR read noise at ISO 100, DN


def groups(stack):
    """-> list of dicts: group, plane, tier, target, shutter (s), iso, at (unix ms), files [4 names]."""
    stack = pathlib.Path(stack)
    out = []
    last_shutter = None
    for line in open(stack / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] == 'capture_intent':
            v = e['data'].get('camera_status', {}).get('properties', {}).get('ShutterSpeed', {}).get('value')
            if v:
                last_shutter = v
            continue
        if e['event'] != 'capture_buffered':
            continue
        r = e['data']['response']
        files = sorted(r['files'], key=lambda f: f['member_index'])
        reply = {(f['group_id'], f['member_index']): f for f in r.get('camera_reply', {}).get('files', [])}
        ex = e['data'].get('exposure') or {}
        sh = ex.get('shutter') or last_shutter
        shutter = None
        if sh:
            num, den = sh >> 16, sh & 0xFFFF
            shutter = num / den if den else None
        focus = [reply.get((f['group_id'], f['member_index']), {}).get('focus') for f in files]
        out.append({'group': files[0]['group_id'], 'plane': files[0].get('plane', e['data'].get('ordinal', -1) + 1),
                    'tier': files[0].get('tier', e['data'].get('tier')) or 'base',
                    'target': e['data'].get('target') or focus[0], 'shutter': shutter, 'iso': ex.get('iso'), 'at': e['unix_ms'],
                    'files': [f['name'] for f in files], 'members': len(files),
                    'focus': [reply.get((f['group_id'], f['member_index']), {}).get('focus') for f in files]})
    return out


def decode(stack, name, scratch=None):
    """-> (cfa float32 black-removed active area, clip bool, pattern 2x2 of 'R','G1','G2','B', meta)."""
    scratch = pathlib.Path(scratch or SCRATCH / 'tmp')
    scratch.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(stack) / (name + '.straw')
    if src.exists():
        subprocess.run([str(ARCHIVE), 'restore', str(src), '--output-dir', str(scratch)], check=True, capture_output=True)
        path = scratch / name
        temp = True
    else:
        path = pathlib.Path(stack) / name
        temp = False
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            sizes = raw.sizes
    finally:
        if temp:
            path.unlink()
    t, l, h, w = sizes.crop_top_margin, sizes.crop_left_margin, sizes.crop_height, sizes.crop_width
    img = img[t:t + h, l:l + w]
    assert t % 2 == 0 and l % 2 == 0
    cfa = img.astype(np.float32)
    pattern = [[None, None], [None, None]]
    g = 0
    for y in (0, 1):
        for x in (0, 1):
            c = desc[pat[y, x]]
            if c == 'G':
                g += 1
                c = 'G%d' % g
            pattern[y][x] = c
            cfa[y::2, x::2] -= black[pat[y, x]]
    clip = img >= CONTAINER_MAX - 2
    return cfa, clip, pattern, {'black': float(black.mean()), 'raw_max': int(img.max())}


def lattice(cfa, pattern, colour):
    for y in (0, 1):
        for x in (0, 1):
            if pattern[y][x] == colour:
                return cfa[y::2, x::2], (y, x)
    raise KeyError(colour)
