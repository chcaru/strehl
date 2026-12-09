| Set | Fold | Render | Arm | Runs (s) | Median (s) | Against off | CPU load before (%) | Hashes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scarab | gpu | later | off | 33.9, 32.4, 32.8 | 32.8 |  | 1.6, 2.1, 1.4 | f60451b2f063 |
| scarab | gpu | later | on | 34.1, 34.2, 33.9 | 34.1 | +1.3 s (+4.0 %) | 1.6, 2.3, 1.3 | 350c6dd9c412 |
| scarab | gpu | later | uncut | 34.8, 35.3, 35.0 | 35.0 | +2.3 s (+6.9 %) | 2.4, 1.2, 1.0 | 350c6dd9c412 |
| scarab | cpu | later | off | 208.7, 206.4, 207.2 | 207.2 |  | 2.0, 1.1, 1.8 | f60451b2f063 |
| scarab | cpu | later | on | 214.6, 212.8, 213.3 | 213.3 | +6.1 s (+2.9 %) | 1.7, 1.6, 1.3 | 350c6dd9c412 |
| scarab | cpu | later | uncut | 219.1, 219.6, 219.5 | 219.5 | +12.4 s (+6.0 %) | 1.9, 1.5, 1.7 | 350c6dd9c412 |
| butterfly | gpu | later | off | 50.8, 51.3, 50.1 | 50.8 |  | 1.4, 1.6, 1.9 | 3186746478f6 |
| butterfly | gpu | later | on | 52.5, 53.0, 53.2 | 53.0 | +2.2 s (+4.4 %) | 1.3, 2.3, 1.5 | 1ec38ca1bbcb |
| butterfly | cpu | later | off | 172.0, 169.1, 169.2 | 169.2 |  | 2.2, 1.1, 1.0 | 3186746478f6 |
| butterfly | cpu | later | on | 173.4, 173.5, 173.6, 173.0 | 173.5 | +4.3 s (+2.5 %) | 1.8, 1.3, 2.8, 1.1 | 1ec38ca1bbcb |
| scarab | gpu | first | off | 56.5, 56.1, 56.7 | 56.5 |  | 1.5, 1.1, 1.7 | f60451b2f063 |
| scarab | gpu | first | on | 58.1, 57.8, 57.8 | 57.8 | +1.3 s (+2.3 %) | 1.1, 0.8, 2.3 | 350c6dd9c412 |
| scarab | cpu | first | off | 253.3, 251.6, 251.7 | 251.7 |  | 1.2, 1.2, 1.0 | f60451b2f063 |
| scarab | cpu | first | on | 257.6, 257.3, 258.0 | 257.6 | +5.9 s (+2.3 %) | 1.7, 2.0, 2.4 | 350c6dd9c412 |
| butterfly | gpu | first | off | 73.2, 74.6, 74.0 | 74.0 |  | 1.6, 1.6, 1.1 | 3186746478f6 |
| butterfly | gpu | first | on | 75.4, 75.5, 75.3 | 75.4 | +1.5 s (+2.0 %) | 1.8, 2.1, 1.2 | 1ec38ca1bbcb |
| butterfly | cpu | first | off | 207.0, 207.6, 206.4 | 207.0 |  | 1.5, 1.3, 1.2 | 3186746478f6 | OVERLAP/FAIL: butterfly-cpu-first-off-r2
| butterfly | cpu | first | on | 212.9, 212.8 | 212.8 | +5.8 s (+2.8 %) | 1.8, 1.2 | 1ec38ca1bbcb |

### scarab, gpu fold, later render (medians, ms)

| Phase | off | on | uncut |
| --- | --- | --- | --- |
| fold: folded (s x 1000) | 21100 | 21000 | 21300 |
| glint: blended | 0 | 17 | 16 |
| glint: its chroma smoothing | 0 | 76 | 144 |
| glint: mask (body level, cores, conservation, growth) | 0 | 186 | 110 |
| glint: rows and tiles | 0 | 2 | 1 |
| glint: the device's totals read back | 0 | 234 | 241 |
| glint: the layer from its totals | 0 | 40 | 40 |
| glint: the ring's low-pass excess | 0 | 243 | 471 |
| glint: the target blended in | 0 | 15 | 15 |
| glint: the write (with or without the layer) | 799 | 797 | 955 |
| restore: a channel's restoration (glints carried) | 1099 | 1570 | 1052 |
| restore: body blocks | 0 | 80 | 0 |
| restore: convolved (CPU, its tiles) | 0 | 596 | 0 |
| restore: fits and kernel design | 112 | 110 | 133 |
| restore: highlight guard | 55 | 50 | 55 |
| restore: split | 0 | 128 | 0 |
| restore: the glint layer's rows, that channel | 0 | 0 | 1044 |
| restore: tile spectra | 112 | 85 | 86 |
| restore: written | 0 | 34 | 0 |

### scarab, cpu fold, later render (medians, ms)

| Phase | off | on | uncut |
| --- | --- | --- | --- |
| fold: folded (s x 1000) | 181900 | 187000 | 191900 |
| fold: glint layer: add (fold thread) | 0 | 3440 | 14270 |
| fold: glint layer: frame weights (prep) | 0 | 3570 | 0 |
| glint: blended | 0 | 15 | 16 |
| glint: its chroma smoothing | 0 | 77 | 144 |
| glint: mask (body level, cores, conservation, growth) | 0 | 89 | 204 |
| glint: rows and tiles | 0 | 3 | 1 |
| glint: the layer from its totals | 0 | 41 | 37 |
| glint: the ring's low-pass excess | 0 | 301 | 323 |
| glint: the target blended in | 0 | 16 | 13 |
| glint: the write (with or without the layer) | 753 | 759 | 864 |
| restore: a channel's restoration (glints carried) | 1992 | 2532 | 1884 |
| restore: body blocks | 0 | 80 | 0 |
| restore: convolved (CPU, its tiles) | 0 | 1031 | 0 |
| restore: fits and kernel design | 247 | 84 | 110 |
| restore: highlight guard | 60 | 53 | 52 |
| restore: split | 0 | 632 | 0 |
| restore: the glint layer's rows, that channel | 0 | 0 | 1910 |
| restore: tile spectra | 109 | 85 | 88 |
| restore: written | 0 | 65 | 0 |

### butterfly, gpu fold, later render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 34500 | 34500 |
| glint: blended | 0 | 21 |
| glint: its chroma smoothing | 0 | 120 |
| glint: mask (body level, cores, conservation, growth) | 0 | 133 |
| glint: rows and tiles | 0 | 2 |
| glint: the device's totals read back | 0 | 175 |
| glint: the layer from its totals | 0 | 38 |
| glint: the ring's low-pass excess | 0 | 314 |
| glint: the target blended in | 0 | 23 |
| glint: the write (with or without the layer) | 707 | 658 |
| restore: a channel's restoration (glints carried) | 1169 | 1742 |
| restore: body blocks | 0 | 113 |
| restore: convolved (CPU, its tiles) | 0 | 993 |
| restore: fits and kernel design | 105 | 107 |
| restore: highlight guard | 78 | 49 |
| restore: split | 0 | 203 |
| restore: tile spectra | 97 | 102 |
| restore: written | 0 | 57 |

### butterfly, cpu fold, later render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 139600 | 142450 |
| fold: glint layer: add (fold thread) | 0 | 4820 |
| fold: glint layer: frame weights (prep) | 0 | 1485 |
| glint: blended | 0 | 21 |
| glint: its chroma smoothing | 0 | 120 |
| glint: mask (body level, cores, conservation, growth) | 0 | 134 |
| glint: rows and tiles | 0 | 2 |
| glint: the layer from its totals | 0 | 38 |
| glint: the ring's low-pass excess | 0 | 357 |
| glint: the target blended in | 0 | 22 |
| glint: the write (with or without the layer) | 714 | 708 |
| restore: a channel's restoration (glints carried) | 1943 | 2954 |
| restore: body blocks | 0 | 92 |
| restore: convolved (CPU, its tiles) | 0 | 1257 |
| restore: fits and kernel design | 98 | 103 |
| restore: highlight guard | 68 | 50 |
| restore: split | 0 | 652 |
| restore: tile spectra | 323 | 100 |
| restore: written | 0 | 87 |

### scarab, gpu fold, first render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 25500 | 25800 |
| glint: blended | 0 | 18 |
| glint: its chroma smoothing | 0 | 80 |
| glint: mask (body level, cores, conservation, growth) | 0 | 89 |
| glint: rows and tiles | 0 | 2 |
| glint: the device's totals read back | 0 | 245 |
| glint: the layer from its totals | 0 | 39 |
| glint: the ring's low-pass excess | 0 | 210 |
| glint: the target blended in | 0 | 14 |
| glint: the write (with or without the layer) | 785 | 876 |
| restore: a channel's restoration (glints carried) | 1276 | 1366 |
| restore: body blocks | 0 | 83 |
| restore: convolved (CPU, its tiles) | 0 | 595 |
| restore: fits and kernel design | 113 | 106 |
| restore: highlight guard | 55 | 64 |
| restore: split | 0 | 157 |
| restore: tile spectra | 184 | 227 |
| restore: written | 0 | 32 |

### scarab, cpu fold, first render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 205500 | 209800 |
| fold: glint layer: add (fold thread) | 0 | 4360 |
| fold: glint layer: frame weights (prep) | 0 | 3710 |
| glint: blended | 0 | 14 |
| glint: its chroma smoothing | 0 | 74 |
| glint: mask (body level, cores, conservation, growth) | 0 | 112 |
| glint: rows and tiles | 0 | 3 |
| glint: the layer from its totals | 0 | 40 |
| glint: the ring's low-pass excess | 0 | 237 |
| glint: the target blended in | 0 | 14 |
| glint: the write (with or without the layer) | 817 | 739 |
| restore: a channel's restoration (glints carried) | 1931 | 2539 |
| restore: body blocks | 0 | 83 |
| restore: convolved (CPU, its tiles) | 0 | 642 |
| restore: fits and kernel design | 224 | 108 |
| restore: highlight guard | 101 | 54 |
| restore: split | 0 | 606 |
| restore: tile spectra | 156 | 89 |
| restore: written | 0 | 33 |

### butterfly, gpu fold, first render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 43100 | 43600 |
| glint: blended | 0 | 21 |
| glint: its chroma smoothing | 0 | 120 |
| glint: mask (body level, cores, conservation, growth) | 0 | 173 |
| glint: rows and tiles | 0 | 2 |
| glint: the device's totals read back | 0 | 213 |
| glint: the layer from its totals | 0 | 39 |
| glint: the ring's low-pass excess | 0 | 335 |
| glint: the target blended in | 0 | 21 |
| glint: the write (with or without the layer) | 664 | 794 |
| restore: a channel's restoration (glints carried) | 1040 | 1869 |
| restore: body blocks | 0 | 88 |
| restore: convolved (CPU, its tiles) | 0 | 991 |
| restore: fits and kernel design | 110 | 88 |
| restore: highlight guard | 55 | 49 |
| restore: split | 0 | 201 |
| restore: tile spectra | 149 | 100 |
| restore: written | 0 | 57 |

### butterfly, cpu fold, first render (medians, ms)

| Phase | off | on |
| --- | --- | --- |
| fold: folded (s x 1000) | 160200 | 164450 |
| fold: glint layer: add (fold thread) | 0 | 4675 |
| fold: glint layer: frame weights (prep) | 0 | 1570 |
| glint: blended | 0 | 20 |
| glint: its chroma smoothing | 0 | 131 |
| glint: mask (body level, cores, conservation, growth) | 0 | 250 |
| glint: rows and tiles | 0 | 2 |
| glint: the layer from its totals | 0 | 38 |
| glint: the ring's low-pass excess | 0 | 486 |
| glint: the target blended in | 0 | 24 |
| glint: the write (with or without the layer) | 753 | 674 |
| restore: a channel's restoration (glints carried) | 1954 | 2971 |
| restore: body blocks | 0 | 101 |
| restore: convolved (CPU, its tiles) | 0 | 1249 |
| restore: fits and kernel design | 111 | 111 |
| restore: highlight guard | 62 | 53 |
| restore: split | 0 | 660 |
| restore: tile spectra | 238 | 122 |
| restore: written | 0 | 75 |

