# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_GUIDE_TONE=on

## gpu fold

(Wall times removed: renders ran on a shared machine; not timings.)

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.000 | 1.000 | 1.000 | 320.74 | 320.95 |
| 0.08-0.16 | 1.000 | 1.000 | 1.000 | 40.71 | 40.67 |
| 0.16-0.24 | 1.000 | 1.000 | 1.000 | 13.65 | 13.65 |
| 0.24-0.32 | 1.000 | 1.000 | 1.000 | 7.09 | 7.10 |
| 0.32-0.45 | 1.000 | 1.000 | 1.000 | 2.16 | 2.16 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.000 | 1.000 | 1.000 | 413.50 | 413.49 |
| 0.08-0.16 | 1.000 | 1.000 | 1.000 | 84.76 | 84.76 |
| 0.16-0.24 | 1.000 | 1.000 | 1.000 | 25.66 | 25.66 |
| 0.24-0.32 | 1.000 | 1.000 | 1.000 | 8.53 | 8.53 |
| 0.32-0.45 | 1.000 | 1.000 | 1.000 | 2.28 | 2.30 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.000 | 1.000 | 1.000 | 401.02 | 401.02 |
| 0.08-0.16 | 1.000 | 1.000 | 1.000 | 71.59 | 71.59 |
| 0.16-0.24 | 1.000 | 1.000 | 1.000 | 22.56 | 22.56 |
| 0.24-0.32 | 1.000 | 1.000 | 1.000 | 9.15 | 9.15 |
| 0.32-0.45 | 1.000 | 1.000 | 1.000 | 2.59 | 2.58 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 443 | 0.097 | 0.211 | [0.098, 0.102, 0.079] |
| switch | blue | 443 | 0.069 | 0.184 | [0.042, 0.069, 0.156] |
