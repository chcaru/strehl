"""Fusion lane controls: read a planted stack's analysis against what was planted.

  python controls.py <synth name> <run.json>

Checks: (1) placement recovered per plane (px, error rms and worst within +-5 planes of the depth);
(2) coherent widths per ring against the planted s(f); (3) the nearest plane's noise per ring against the
planted variance pushed through the same spectrum code; (4) the matched filter's noise at matched MTF
against 1 / sum h^2 over the planes used; (5) the placebo against the plain mean.
"""
import json
import sys

import numpy as np

import core
import fz

name, runp = sys.argv[1], sys.argv[2]
P = json.load(open(fz.SCR / 'raw' / name / 'planted.json'))
R = json.load(open(runp))
tiles = {t['t']: t for t in R['tiles']}

# 1. placement
err, err_near = [], []
for pt in P['tiles']:
    t = tiles.get(pt['tile'])
    if t is None:
        continue
    kref = t['kref']
    for ks, sh in t['shifts'].items():
        k = int(ks)
        planted = np.array(pt['shifts'][k]) - np.array(pt['shifts'][kref])
        e = np.array(sh) + planted            # the recovered shift undoes the planted one
        err.append(e)
        if abs(k - t['D']) <= 5:
            err_near.append(e)
err, err_near = np.array(err), np.array(err_near)
print('1. placement: error rms %.4f px (all planes within the lag window), %.4f px within +-5 planes; worst %.3f / %.3f px' % (
    np.sqrt((err ** 2).sum(1).mean()), np.sqrt((err_near ** 2).sum(1).mean()), np.abs(err).max(), np.abs(err_near).max()))
print('   depth: planted D0 minus fitted D: %s' % np.round([pt['D0'] - tiles[pt['tile']]['D'] for pt in P['tiles'] if pt['tile'] in tiles], 3))

# 2. widths
sp, sm, su = np.array(P['s_ring']), np.array(R['s_ring']), np.array(R['s_ring_unregistered'])
print('2. widths: measured / planted per ring: %s' % np.round(sm / sp, 3))
print('   median ratio %.3f, worst %.3f (grid resolution 2.7 %%); unregistered median ratio %.3f' % (
    np.median(sm / sp), np.abs(sm / sp - 1).max() + 1, np.median(su / sp)))

# 3. noise
rng = np.random.default_rng(3)
exp = np.zeros(fz.NR)
for pt in P['tiles']:
    if pt['tile'] not in tiles:
        continue
    lvl = tiles[pt['tile']]['level']
    kref = tiles[pt['tile']]['kref']
    arr = np.load(fz.SCR / 'raw' / name / 'crops' / ('%04d.npy' % kref), mmap_mode='r')
    img = np.asarray(arr[pt['tile']], float).mean(2)
    var = P['noise'] * (core.GAIN_DN_PER_E * np.maximum(img, 0) + core.READ_DN ** 2)
    acc = np.zeros(fz.NR)
    for _ in range(8):
        acc += fz.ring_sum(np.abs(fz.spec(rng.standard_normal((fz.CROP, fz.CROP)) * np.sqrt(var), lvl)) ** 2)
    exp += acc / 8
got = np.array(R['rows']['nearest plane']['ring_noise'])
print('3. noise of the nearest plane, measured / planted (the planted variance map through the same code) per band: %s' % fz.fmt(fz.band_sum(got) / fz.band_sum(exp)))

# 4. the bound
cap = R['cap']
j = np.arange(-40, 41)
pred = []
for b in range(3):
    sel = core.RB == b
    # per tile the planes used are those within cap of D; D is not an integer, average over the offset
    v = []
    for off in np.linspace(0, 1, 11):
        jj = j + off
        use = np.abs(jj) <= cap
        v.append(np.mean([1 / np.exp(-jj[use] ** 2 / s ** 2).sum() for s in sp[sel]]))
    pred.append(np.mean(v))
m = R['rows']['matched, ring widths']['noise_at_matched_mtf']
print('4. matched filter, noise at matched MTF: measured %s, bound 1 / sum h^2 %s' % (fz.fmt(m), fz.fmt(pred)))
pm = R['rows']['pyramid matched']['noise_at_matched_mtf'] if 'pyramid matched' in R['rows'] else [np.nan] * 3
print('   pyramid matched (per-pixel depth): %s' % fz.fmt(pm))

# 5. placebo
pl = R['rows']['placebo: matched, planes shuffled in depth']['noise_at_matched_mtf']
mn = R['rows']['mean of all']['noise_at_matched_mtf']
print('5. placebo (planes shuffled in depth) noise at matched MTF %s; plain mean of the same planes %s; matched %s' % (fz.fmt(pl), fz.fmt(mn), fz.fmt(m)))
