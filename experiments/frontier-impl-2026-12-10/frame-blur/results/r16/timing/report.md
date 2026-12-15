# Rule 51 timing of the smear report (lane frame-blur, round 15)

- Engine r15: `strehl 0.1.0-alpha.6 (e2ed798cfc22)`, SHA-256 `6c7b95d09d946bb97e63edc7107754a322421acb5884376599b88e7bcc1dce31`.
- Engine c10: `strehl 0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)`, SHA-256 `8cb96750786ef8d25b7d2dea003a9e0e4207e281a981defbb4f4627d15f2f9f3`.
- Desktop r15: SHA-256 `d4f8b93dba8c68f50f9886ff2e84b777bdcf96828f45a647fdbaede18d8e6839`.
- Desktop c10: SHA-256 `04b27bf65330294e349700ddab579ce77027e52064fb254caa326913a176878c`.
- Desktop tests: SHA-256 `98bcc1657d763cfaea1b3eedba0e12a97b3cdbb76f7fe6c0c283990de3c10a2e`.
- Host at start: `{"at": "2026-12-14T06:14:11", "cpu_pct": 1.2, "free_gb": 39.5, "wow": false, "quiet_flag": true, "other_strehl": [], "idle_s": 25276, "base_cpu_s": 1927.34}`.
- Plan per cell and stack: ['cold', 'off', 'auto', 'auto', 'off', 'off', 'auto', 'c10']. A run is not counted under load: Wow.exe, CPU over 10 % before or after, or a Strehl process this script did not start.

## A. The checker (`strehl follow`), default workers
  - typical A1, cold run (not counted): wall 9.63 s, check 0.2843 s a plane, measure 0.0106 s a plane, peak private 3.71 GB, working set 3.57 GB
  - typical A1, off: wall 9.22 s, check 0.2756 s a plane, measure None s a plane, peak private 3.71 GB, working set 3.52 GB; wall 9.23 s, check 0.2777 s a plane, measure None s a plane, peak private 3.71 GB, working set 3.56 GB; wall 9.23 s, check 0.276 s a plane, measure None s a plane, peak private 3.75 GB, working set 3.45 GB
  - typical A1, auto: wall 9.63 s, check 0.2887 s a plane, measure 0.0108 s a plane, peak private 3.81 GB, working set 3.68 GB; wall 9.63 s, check 0.2841 s a plane, measure 0.0107 s a plane, peak private 3.72 GB, working set 3.56 GB; wall 9.63 s, check 0.2886 s a plane, measure 0.0108 s a plane, peak private 3.89 GB, working set 3.56 GB
  - typical A1, c10: wall 9.43 s, check 0.2762 s a plane, measure None s a plane, peak private 3.68 GB, working set 3.53 GB
  - trigger S-on, cold run (not counted): wall 4.82 s, check 0.2812 s a plane, measure 0.0107 s a plane, peak private 2.79 GB, working set 2.64 GB
  - trigger S-on, off: wall 4.42 s, check 0.2645 s a plane, measure None s a plane, peak private 2.65 GB, working set 2.48 GB; wall 4.62 s, check 0.2671 s a plane, measure None s a plane, peak private 2.74 GB, working set 2.66 GB; wall 4.61 s, check 0.2671 s a plane, measure None s a plane, peak private 2.62 GB, working set 2.56 GB
  - trigger S-on, auto: wall 4.61 s, check 0.2772 s a plane, measure 0.0106 s a plane, peak private 2.79 GB, working set 2.62 GB; wall 4.61 s, check 0.279 s a plane, measure 0.0105 s a plane, peak private 2.74 GB, working set 2.51 GB; wall 4.82 s, check 0.2817 s a plane, measure 0.0106 s a plane, peak private 2.77 GB, working set 2.68 GB
  - trigger S-on, c10: wall 4.61 s, check 0.2703 s a plane, measure None s a plane, peak private 2.68 GB, working set 2.5 GB

## B. The render, both passes, GPU and CPU fold, no stored verdict
  - typical A1, GPU fold, cold run (not counted): wall 28.08 s, passes ['9.2 s', '12.7 s'], peak private 30.57 GB, working set 15.32 GB, `moved` 0
  - typical A1, GPU fold, off: wall 27.07 s, passes ['8.3 s', '12.9 s'], peak private 30.38 GB, working set 15.1 GB, `moved` 0; wall 25.06 s, passes ['6.0 s', '13.2 s'], peak private 31.03 GB, working set 15.75 GB, `moved` 0; wall 25.07 s, passes ['5.8 s', '13.2 s'], peak private 30.36 GB, working set 14.83 GB, `moved` 0
  - typical A1, GPU fold, auto: wall 24.67 s, passes ['5.9 s', '13.0 s'], peak private 30.51 GB, working set 15.03 GB, `moved` 0; wall 25.07 s, passes ['5.9 s', '13.2 s'], peak private 30.64 GB, working set 14.87 GB, `moved` 0; wall 24.47 s, passes ['5.7 s', '12.8 s'], peak private 30.59 GB, working set 15.16 GB, `moved` 0
  - typical A1, GPU fold, c10: wall 27.68 s, passes ['8.5 s', '13.2 s'], peak private 30.97 GB, working set 15.57 GB, `moved` 0
  - masters: ['auto `4a6aeac406e977a2`', 'c10 `4a6aeac406e977a2`', 'cold `4a6aeac406e977a2`', 'off `4a6aeac406e977a2`']
  - typical A1, CPU fold, cold run (not counted): wall 68.2 s, passes ['12.2 s', '49.1 s'], peak private 33.19 GB, working set 32.0 GB, `moved` 0
  - typical A1, CPU fold, off: wall 66.01 s, passes ['11.9 s', '47.3 s'], peak private 31.73 GB, working set 30.61 GB, `moved` 0; wall 66.19 s, passes ['12.0 s', '47.6 s'], peak private 30.92 GB, working set 29.7 GB, `moved` 0; wall 65.99 s, passes ['11.7 s', '47.6 s'], peak private 32.05 GB, working set 30.65 GB, `moved` 0
  - typical A1, CPU fold, auto: wall 65.6 s, passes ['11.8 s', '47.2 s'], peak private 32.11 GB, working set 31.03 GB, `moved` 0; wall 66.0 s, passes ['11.9 s', '47.5 s'], peak private 31.13 GB, working set 29.9 GB, `moved` 0; wall 65.79 s, passes ['11.9 s', '47.4 s'], peak private 31.49 GB, working set 30.32 GB, `moved` 0
  - typical A1, CPU fold, c10: wall 66.0 s, passes ['12.0 s', '47.5 s'], peak private 30.34 GB, working set 29.14 GB, `moved` 0
  - masters: ['auto `4a6aeac406e977a2`', 'c10 `4a6aeac406e977a2`', 'cold `4a6aeac406e977a2`', 'off `4a6aeac406e977a2`']
  - trigger S-on, GPU fold, cold run (not counted): wall 21.86 s, passes ['7.7 s', '11.4 s'], peak private 28.62 GB, working set 13.63 GB, `moved` 0
  - trigger S-on, GPU fold, off: wall 22.26 s, passes ['7.6 s', '11.8 s'], peak private 30.21 GB, working set 15.08 GB, `moved` 0; wall 21.46 s, passes ['7.6 s', '11.0 s'], peak private 29.85 GB, working set 14.71 GB, `moved` 0; wall 22.26 s, passes ['7.8 s', '11.6 s'], peak private 30.22 GB, working set 15.07 GB, `moved` 0
  - trigger S-on, GPU fold, auto: wall 21.86 s, passes ['7.7 s', '11.4 s'], peak private 31.27 GB, working set 16.14 GB, `moved` 0; wall 21.86 s, passes ['7.5 s', '11.4 s'], peak private 30.65 GB, working set 15.5 GB, `moved` 0; wall 22.06 s, passes ['7.4 s', '11.8 s'], peak private 29.58 GB, working set 14.45 GB, `moved` 0
  - trigger S-on, GPU fold, c10: wall 21.86 s, passes ['7.6 s', '11.6 s'], peak private 30.02 GB, working set 14.92 GB, `moved` 0
  - masters: ['auto `ea7e9cea34c02e16`', 'c10 `ea7e9cea34c02e16`', 'cold `ea7e9cea34c02e16`', 'off `ea7e9cea34c02e16`']
  - trigger S-on, CPU fold, cold run (not counted): wall 48.13 s, passes ['13.7 s', '30.9 s'], peak private 28.1 GB, working set 27.36 GB, `moved` 0
  - trigger S-on, CPU fold, off: wall 48.73 s, passes ['14.1 s', '31.2 s'], peak private 28.08 GB, working set 27.11 GB, `moved` 0; wall 48.52 s, passes ['14.1 s', '31.2 s'], peak private 27.91 GB, working set 26.94 GB, `moved` 0 **INCOMPLETE: 2 of 3 counted**
  - trigger S-on, CPU fold, auto: wall 47.92 s, passes ['13.9 s', '30.6 s'], peak private 29.73 GB, working set 28.75 GB, `moved` 0; wall 48.13 s, passes ['14.4 s', '30.5 s'], peak private 28.32 GB, working set 27.58 GB, `moved` 0; wall 49.33 s, passes ['14.2 s', '32.0 s'], peak private 28.61 GB, working set 27.84 GB, `moved` 0
  - trigger S-on, CPU fold, c10: wall 49.14 s, passes ['14.3 s', '31.6 s'], peak private 27.88 GB, working set 27.08 GB, `moved` 0
  - trigger S-on, CPU fold, off run 5 NOT COUNTED: CPU 24 % after
  - masters: ['auto `ea7e9cea34c02e16`', 'c10 `ea7e9cea34c02e16`', 'cold `ea7e9cea34c02e16`', 'off `ea7e9cea34c02e16`']

## C. A render with a stored verdict (trigger stack, GPU fold, the checker's cache)
  - trigger S-on, GPU fold, cold run (not counted): wall 21.06 s, passes ['7.2 s', '11.7 s'], peak private 29.69 GB, working set 14.57 GB, `moved` 1
  - trigger S-on, GPU fold, off: wall 21.46 s, passes ['7.4 s', '12.1 s'], peak private 31.2 GB, working set 15.99 GB, `moved` 0; wall 21.06 s, passes ['7.3 s', '11.6 s'], peak private 30.69 GB, working set 15.46 GB, `moved` 0; wall 20.86 s, passes ['7.3 s', '11.4 s'], peak private 31.02 GB, working set 15.74 GB, `moved` 0
  - trigger S-on, GPU fold, auto: wall 21.26 s, passes ['7.5 s', '11.6 s'], peak private 30.44 GB, working set 15.31 GB, `moved` 1; wall 21.06 s, passes ['7.3 s', '11.7 s'], peak private 31.55 GB, working set 16.28 GB, `moved` 1 **INCOMPLETE: 2 of 3 counted**
  - trigger S-on, GPU fold, c10: wall 21.46 s, passes ['7.2 s', '12.0 s'], peak private 32.48 GB, working set 17.04 GB, `moved` 0
  - trigger S-on, GPU fold, auto run 3 NOT COUNTED: CPU 10 % before
  - masters: ['auto `ea7e9cea34c02e16`', 'c10 `ea7e9cea34c02e16`', 'cold `ea7e9cea34c02e16`', 'off `ea7e9cea34c02e16`']

## D. The desktop
- (1) the checker's end, typical A1, five times each: checker-end mode=off ms=0.00,0.00,0.00,0.00,0.00; checker-end mode=auto ms=5.55,7.98,3.92,3.55,3.43 (exit 0)
- (1) the checker's end, trigger S-on, five times each: checker-end mode=off ms=0.00,0.00,0.00,0.00,0.00; checker-end mode=auto ms=3.83,5.99,2.13,2.17,2.11 (exit 0)
- (2) smoothness run 0 (r15 desktop, the saved render off): exit 0
- (2) smoothness run 1 (r15 desktop, the saved render auto): exit 0
- (2) smoothness run 2 (r15 desktop, the saved render auto): exit 0
- (2) smoothness run 3 (r15 desktop, the saved render off): exit 0
- (2) smoothness run 4 (c10 desktop, the saved render off): exit 0
  - compare r15/off against r15/auto: exit 0 (0 no regression, 1 regression, 2 not comparable)
  - compare r15/off against r15/auto: exit 0 (0 no regression, 1 regression, 2 not comparable)
  - compare c10/off against r15/auto: exit 0 (0 no regression, 1 regression, 2 not comparable)

- Captures unchanged: {'typical A1': True, 'trigger S-on': True}.
- Host at end: `{"at": "2026-12-14T06:43:59", "cpu_pct": 2.3, "free_gb": 35.8, "wow": false, "quiet_flag": true, "other_strehl": [], "idle_s": 27064, "base_cpu_s": 1927.34}`.
- Cells not run: none.
