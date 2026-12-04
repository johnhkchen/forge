# Efficiency: The street's boardwalks, four ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 0,1, mid-afternoon, ground floor cut away, toons left out. 2 s.

**Budget (the page's own reading, phone size):** 13,198 triangles drawn of 200,000, 6.0 MB of 70, 7 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Board | 8 | 11,964 | 30,356 | 0.394 | 12,278 | 0.974 | 42.6 | 105.2 | 0.01 | 8 of 17 |
| Plan | 16 | 11,964 | 122,412 | 0.098 | 48,457 | 0.247 | 10.6 | 26.7 | 0.003 | 2 of 17 |
| Room | 24 | 11,964 | 274,572 | 0.044 | 116,771 | 0.102 | 4.7 | 11.1 | 0.001 | 0 of 17 |

## Board (8 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bw-boards-10 (greybox) | 1 | 996 | 971.0 | 1.026 | 0 | 110.8 | 40% (4%) | 38% | 0.388 | 7 | 1.38 / 2.21 | #ed9b5b #ffbf80 #bf7640 |
| bw-boards-40 (greybox) | 1 | 3,756 | 3671.5 | 1.023 | 0 | 110.5 | 40% (6%) | 37% | 0.391 | 5 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-boards-5 (greybox) | 1 | 516 | 509.5 | 1.013 | 0 | 109.4 | 40% (4%) | 36% | 0.392 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-boards-20 (greybox) | 1 | 1,908 | 1906.5 | 1.001 | 0 | 108.1 | 41% (3%) | 38% | 0.411 | 5 | 2.21 / 2.21 | #bf7640 #ffbf80 #ed9b5b |
| bw-boards-wide-20 (greybox) | 1 | 1,116 | 1911.5 | 0.584 | 0 | 63.1 | 46% (6%) | 43% | 0.784 | 5 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-naive-5 (greybox) | 1 | 132 | 495.5 | 0.266 | 0 | 28.8 | 50% (7%) | 47% | 1.896 | 8 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-seams-5 (greybox) | 1 | 132 | 508.5 | 0.26 | 0 | 28.0 | 57% (4%) | 54% | 2.181 | 7 | 1.93 / 3.15 | #bf7640 #894924 #49372e |
| bw-flat-5 (greybox) | 1 | 132 | 510.0 | 0.259 | 0 | 28.0 | 25% (4%) | 21% | 0.981 | 4 | 8.24 / 8.24 | #ffbf80 #372e24 #805448 |
| bw-naive-10 (greybox) | 1 | 204 | 947.0 | 0.215 | 0 | 23.3 | 47% (6%) | 44% | 2.199 | 6 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-seams-10 (greybox) | 1 | 204 | 973.5 | 0.21 | 0 | 22.6 | 61% (3%) | 53% | 2.892 | 6 | 3.1 / 4.28 | #ed9b5b #894924 #ffbf80 |
| bw-flat-10 (greybox) | 1 | 204 | 975.0 | 0.209 | 0 | 22.6 | 21% (3%) | 17% | 1.011 | 4 | 8.24 / 8.24 | #ffbf80 #372e24 #805448 |
| bw-naive-20 (greybox) | 1 | 324 | 1856.0 | 0.175 | 0 | 18.9 | 42% (6%) | 39% | 2.413 | 6 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-flat-20 (greybox) | 1 | 324 | 1911.0 | 0.17 | 0 | 18.3 | 18% (3%) | 10% | 1.079 | 5 | 3.67 / 3.67 | #ed9b5b #644940 #774433 |
| bw-seams-20 (greybox) | 1 | 324 | 1913.5 | 0.169 | 0 | 18.3 | 61% (3%) | 58% | 3.605 | 6 | 4.28 / 4.28 | #ffbf80 #894924 #ed9b5b |
| bw-naive-40 (greybox) | 1 | 564 | 3729.0 | 0.151 | 0 | 16.3 | 41% (6%) | 38% | 2.714 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-seams-40 (greybox) | 1 | 564 | 3784.0 | 0.149 | 0 | 16.1 | 57% (3%) | 54% | 3.81 | 6 | 3.1 / 4.28 | #894924 #ed9b5b #ffbf80 |
| bw-flat-40 (greybox) | 1 | 564 | 3783.5 | 0.149 | 0 | 16.1 | 18% (3%) | 10% | 1.186 | 5 | 3.67 / 3.67 | #ed9b5b #644940 #774433 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bw-boards-5 (greybox) | 1 | 516 | 2022.5 | 0.255 | 0 | 27.6 | 41% (6%) | 38% | 1.61 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-boards-10 (greybox) | 1 | 996 | 3908.0 | 0.255 | 0 | 27.5 | 40% (4%) | 37% | 1.568 | 5 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-boards-20 (greybox) | 1 | 1,908 | 7644.5 | 0.25 | 0 | 27.0 | 42% (4%) | 39% | 1.681 | 5 | 2.21 / 2.21 | #ffbf80 #bf7640 #ed9b5b |
| bw-boards-40 (greybox) | 1 | 3,756 | 15111.5 | 0.249 | 0 | 26.8 | 41% (3%) | 38% | 1.653 | 5 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-boards-wide-20 (greybox) | 1 | 1,116 | 7639.0 | 0.146 | 0 | 15.8 | 50% (3%) | 43% | 3.398 | 5 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-seams-5 (greybox) | 1 | 132 | 2031.5 | 0.065 | 0 | 7.0 | 67% (5%) | 70% | 10.356 | 6 | 1.93 / 4.28 | #894924 #bf7640 #ffbf80 |
| bw-naive-5 (greybox) | 1 | 132 | 2033.5 | 0.065 | 0 | 7.0 | 53% (5%) | 50% | 8.116 | 6 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-flat-5 (greybox) | 1 | 132 | 2031.0 | 0.065 | 0 | 7.0 | 18% (4%) | 18% | 2.77 | 4 | 8.24 / 8.24 | #ffbf80 #372e24 #bf895b |
| bw-seams-10 (greybox) | 1 | 204 | 3907.0 | 0.052 | 0 | 5.6 | 53% (4%) | 50% | 10.121 | 6 | 3.1 / 3.1 | #894924 #ed9b5b #bf7640 |
| bw-naive-10 (greybox) | 1 | 204 | 3910.5 | 0.052 | 0 | 5.6 | 48% (4%) | 45% | 9.167 | 6 | 1.38 / 2.21 | #ffbf80 #ed9b5b #bf7640 |
| bw-flat-10 (greybox) | 1 | 204 | 3901.0 | 0.052 | 0 | 5.6 | 16% (3%) | 14% | 2.955 | 4 | 8.24 / 8.24 | #ffbf80 #372e24 #bf895b |
| bw-seams-20 (greybox) | 1 | 324 | 7646.0 | 0.042 | 0 | 4.6 | 60% (4%) | 57% | 14.159 | 6 | 4.28 / 4.28 | #ffbf80 #894924 #bf7640 |
| bw-naive-20 (greybox) | 1 | 324 | 7647.0 | 0.042 | 0 | 4.6 | 44% (4%) | 41% | 10.297 | 6 | 2.21 / 2.21 | #bf7640 #ffbf80 #ed9b5b |
| bw-flat-20 (greybox) | 1 | 324 | 7639.0 | 0.042 | 0 | 4.6 | 15% (3%) | 12% | 3.495 | 4 | 2.98 / 3.67 | #ed9b5b #80522e #644940 |
| bw-seams-40 (greybox) | 1 | 564 | 15113.0 | 0.037 | 0 | 4.0 | 53% (3%) | 56% | 14.236 | 6 | 3.1 / 3.1 | #894924 #ed9b5b #bf7640 |
| bw-naive-40 (greybox) | 1 | 564 | 15115.0 | 0.037 | 0 | 4.0 | 41% (3%) | 39% | 10.909 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-flat-40 (greybox) | 1 | 564 | 15111.5 | 0.037 | 0 | 4.0 | 15% (3%) | 12% | 4.039 | 4 | 3.67 / 3.67 | #ed9b5b #644940 #a46d49 |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bw-boards-5 (greybox) | 1 | 516 | 4573.0 | 0.113 | 0 | 12.2 | 41% (5%) | 38% | 3.644 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-boards-10 (greybox) | 1 | 996 | 8776.0 | 0.113 | 0 | 12.3 | 41% (4%) | 39% | 3.594 | 6 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-boards-20 (greybox) | 1 | 1,908 | 17194.0 | 0.111 | 0 | 12.0 | 43% (4%) | 40% | 3.884 | 6 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-boards-40 (greybox) | 1 | 3,756 | 33706.5 | 0.111 | 0 | 12.0 | 41% (4%) | 38% | 3.668 | 6 | 1.61 / 2.21 | #bf7640 #ed9b5b #ffbf80 |
| bw-boards-wide-20 (greybox) | 1 | 1,116 | 17189.0 | 0.065 | 0 | 7.0 | 44% (4%) | 42% | 6.795 | 6 | 1.38 / 2.21 | #ed9b5b #ffbf80 #bf7640 |
| bw-seams-5 (greybox) | 1 | 132 | 4569.0 | 0.029 | 0 | 3.1 | 60% (5%) | 59% | 20.731 | 6 | 2.21 / 4.28 | #bf7640 #ffbf80 #894924 |
| bw-naive-5 (greybox) | 1 | 132 | 4535.5 | 0.029 | 0 | 3.1 | 44% (4%) | 42% | 15.024 | 6 | 1.38 / 6.96 | #ed9b5b #ffbf80 #49372e |
| bw-flat-5 (greybox) | 1 | 132 | 4576.5 | 0.029 | 0 | 3.1 | 18% (5%) | 17% | 6.297 | 4 | 1.38 / 8.24 | #ffbf80 #ed9b5b #372e24 |
| bw-seams-10 (greybox) | 1 | 204 | 8774.5 | 0.023 | 0 | 2.5 | 75% (4%) | 72% | 32.293 | 6 | 3.1 / 3.1 | #894924 #ed9b5b #bf7640 |
| bw-naive-10 (greybox) | 1 | 204 | 8704.0 | 0.023 | 0 | 2.5 | 41% (4%) | 39% | 17.671 | 6 | 1.38 / 2.21 | #ed9b5b #ffbf80 #bf7640 |
| bw-flat-10 (greybox) | 1 | 204 | 8780.5 | 0.023 | 0 | 2.5 | 16% (4%) | 14% | 6.763 | 4 | 1.38 / 8.24 | #ffbf80 #ed9b5b #372e24 |
| bw-seams-20 (greybox) | 1 | 324 | 17193.0 | 0.019 | 0 | 2.0 | 49% (4%) | 46% | 26.119 | 6 | 2.21 / 4.28 | #bf7640 #ffbf80 #894924 |
| bw-naive-20 (greybox) | 1 | 324 | 17040.5 | 0.019 | 0 | 2.1 | 38% (4%) | 35% | 20.08 | 6 | 1.61 / 2.21 | #ed9b5b #bf7640 #ffbf80 |
| bw-flat-20 (greybox) | 1 | 324 | 17195.5 | 0.019 | 0 | 2.0 | 15% (4%) | 13% | 7.729 | 4 | 1.61 / 3.67 | #ed9b5b #bf7640 #644940 |
| bw-seams-40 (greybox) | 1 | 564 | 34023.5 | 0.017 | 0 | 1.8 | 76% (4%) | 77% | 45.794 | 6 | 3.1 / 3.1 | #894924 #ed9b5b #bf7640 |
| bw-naive-40 (greybox) | 1 | 564 | 34028.5 | 0.017 | 0 | 1.8 | 51% (4%) | 49% | 30.716 | 6 | 3.1 / 3.1 | #ed9b5b #894924 #bf7640 |
| bw-flat-40 (greybox) | 1 | 564 | 33713.0 | 0.017 | 0 | 1.8 | 14% (4%) | 11% | 8.461 | 4 | 1.61 / 3.67 | #ed9b5b #bf7640 #644940 |

## Wood coherence: pine (at room)

Kinds: bw-boards-5, bw-boards-10, bw-boards-20, bw-seams-5, bw-seams-10, bw-seams-20, bw-naive-5, bw-naive-10, bw-naive-20, bw-flat-5, bw-flat-10, bw-flat-20, bw-boards-40, bw-seams-40, bw-naive-40, bw-flat-40, bw-boards-wide-20.

- spread: each kind's median wood colour from the set's median, mean **dE2000 5.3**, worst 13.4; worst pair 23.2
- every wood pixel's spread (L*, a*, b* standard deviation): 14.1, 3.3, 6.2
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 1.6, oak 3.4, walnut 9.9, weathered 18.2, painted 39.8, painted:navy 39.8, painted:oxblood 20.5, painted:cream 14.3, china:blue 35.7, china:rose 23.8, china:sage 26.1, china:mustard 9.0, crust:crumb 7.8, cloth:mustard 9.0, cloth:rose 23.8, cloth:cream 14.3, cloth:sage 26.1, cloth:oxblood 20.5, toon:troll 24.9, toon:troll-face 20.8, toon:teal 34.3, toon:lizard 30.7, toon:belly 14.4, toon:dark 28.5; best fit pine
- per kind: bw-boards-5 0.0, bw-boards-10 0.0, bw-boards-20 0.0, bw-seams-5 13.2, bw-seams-10 13.2, bw-seams-20 13.2, bw-naive-5 0.0, bw-naive-10 0.0, bw-naive-20 0.0, bw-flat-5 10.5, bw-flat-10 10.5, bw-flat-20 1.2, bw-boards-40 0.0, bw-seams-40 13.4, bw-naive-40 13.2, bw-flat-40 1.2, bw-boards-wide-20 0.0

## Wood coherence: all (at room)

Kinds: bw-boards-5, bw-boards-10, bw-boards-20, bw-seams-5, bw-seams-10, bw-seams-20, bw-naive-5, bw-naive-10, bw-naive-20, bw-flat-5, bw-flat-10, bw-flat-20, bw-boards-40, bw-seams-40, bw-naive-40, bw-flat-40, bw-boards-wide-20.

- spread: each kind's median wood colour from the set's median, mean **dE2000 6.1**, worst 13.4; worst pair 23.2
- every wood pixel's spread (L*, a*, b* standard deviation): 15.5, 5.1, 9.4
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 1.6, oak 3.4, walnut 9.9, weathered 18.2, painted 39.8, painted:navy 39.8, painted:oxblood 20.5, painted:cream 14.3, china:blue 35.7, china:rose 23.8, china:sage 26.1, china:mustard 9.0, crust:crumb 7.8, cloth:mustard 9.0, cloth:rose 23.8, cloth:cream 14.3, cloth:sage 26.1, cloth:oxblood 20.5, toon:troll 24.9, toon:troll-face 20.8, toon:teal 34.3, toon:lizard 30.7, toon:belly 14.4, toon:dark 28.5; best fit pine
- per kind: bw-boards-5 0.0, bw-boards-10 13.2, bw-boards-20 0.0, bw-seams-5 13.4, bw-seams-10 13.4, bw-seams-20 13.2, bw-naive-5 0.0, bw-naive-10 0.0, bw-naive-20 0.0, bw-flat-5 10.5, bw-flat-10 10.5, bw-flat-20 1.2, bw-boards-40 0.0, bw-seams-40 13.4, bw-naive-40 13.4, bw-flat-40 1.2, bw-boards-wide-20 0.0
