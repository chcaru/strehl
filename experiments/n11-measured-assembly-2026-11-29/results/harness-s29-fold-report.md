# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_DEMOTED_MEMBERS=fold

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.571 | 0.968 | 1.014 | 320.74 | 357.24 |
| 0.08-0.16 | 0.276 | 0.982 | 0.986 | 40.71 | 41.25 |
| 0.16-0.24 | 0.275 | 0.923 | 0.944 | 13.65 | 13.98 |
| 0.24-0.32 | 0.296 | 0.834 | 0.901 | 7.09 | 7.75 |
| 0.32-0.45 | 0.331 | 0.724 | 0.879 | 2.16 | 2.52 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.472 | 0.890 | 0.991 | 413.50 | 466.33 |
| 0.08-0.16 | 0.267 | 0.936 | 0.967 | 84.76 | 87.68 |
| 0.16-0.24 | 0.262 | 0.934 | 0.931 | 25.66 | 26.67 |
| 0.24-0.32 | 0.270 | 0.839 | 0.893 | 8.53 | 9.36 |
| 0.32-0.45 | 0.308 | 0.762 | 0.887 | 2.28 | 2.69 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.639 | 0.899 | 0.986 | 401.02 | 491.81 |
| 0.08-0.16 | 0.400 | 0.917 | 0.971 | 71.59 | 84.90 |
| 0.16-0.24 | 0.346 | 0.913 | 0.954 | 22.56 | 25.35 |
| 0.24-0.32 | 0.309 | 0.845 | 0.915 | 9.15 | 9.91 |
| 0.32-0.45 | 0.314 | 0.763 | 0.887 | 2.59 | 2.96 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 443 | 0.091 | 0.188 | [0.094, 0.096, 0.075] |
| switch | blue | 443 | 0.066 | 0.179 | [0.042, 0.063, 0.147] |
