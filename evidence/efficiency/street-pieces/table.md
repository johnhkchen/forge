# Efficiency: The street's pieces, two ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 0,1,2,3, mid-afternoon, ground floor cut away, toons left out. 7 s.

**Budget (the page's own reading, phone size):** 7,116 triangles drawn of 200,000, 7.2 MB of 70, 8 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Board | 8 | 6,470 | 10,610 | 0.61 | 4,267 | 1.516 | 67.7 | 168.4 | 0.009 | 11 of 14 |
| Plan | 16 | 6,470 | 42,162 | 0.153 | 16,609 | 0.39 | 17.0 | 43.3 | 0.003 | 7 of 14 |
| Room | 24 | 6,470 | 94,764 | 0.068 | 36,313 | 0.178 | 7.6 | 19.8 | 0.001 | 7 of 14 |
| Close | 48 | 6,470 | 378,755 | 0.017 | 147,261 | 0.044 | 1.9 | 4.9 | 0.0 | 7 of 14 |
| Macro | 96 | 6,470 | 1,513,951 | 0.004 | 571,820 | 0.011 | 0.5 | 1.3 | 0.0 | 4 of 14 |

## Board (8 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 0.2 | 240.0 | 0 | 25920.0 | 0% (0%) | 0% | 0.0 | 1 | 1.0 / 1.0 | #375280 |
| cups-tray (greybox) | 1 | 732 | 6.2 | 117.12 | 0 | 12649.0 | 70% (17%) | 47% | 0.006 | 10 | 1.43 / 1.49 | #76492e #523724 #5b2e1b |
| teapot (greybox) | 1 | 148 | 1.5 | 98.667 | 0 | 10656.0 | 79% (68%) | 79% | 0.008 | 5 | 2.09 / 2.09 | #804861 #491829 #6d495b |
| cups-tray-plain (greybox) | 1 | 492 | 5.8 | 85.565 | 0 | 9241.0 | 57% (24%) | 63% | 0.007 | 9 | 1.69 / 2.54 | #a46449 #6d4937 #24375b |
| cups-tray-far (greybox) | 1 | 156 | 6.0 | 26.0 | 0 | 2808.0 | 75% (25%) | 62% | 0.029 | 11 | 1.43 / 5.6 | #76492e #523724 #b6bf89 |
| teapot-shelves (greybox) | 1 | 1,848 | 99.0 | 18.667 | 0 | 2016.0 | 73% (45%) | 74% | 0.039 | 6 | 1.23 / 1.54 | #3b201a #20100a #522c29 |
| cup-rack (greybox) | 1 | 968 | 86.8 | 11.159 | 0 | 1205.1 | 35% (9%) | 34% | 0.031 | 5 | 3.65 / 3.65 | #c8ad9b #644c57 #76492e |
| front-store-boards (greybox) | 1 | 614 | 1175.2 | 0.522 | 0 | 56.4 | 40% (9%) | 34% | 0.771 | 6 | 1.52 / 3.61 | #766d6d #5b5249 #c8ad9b |
| cups-tray-card (card) | 1 | 2 | 4.5 | 0.444 | 1045.33 | 4456.0 | 82% (62%) | 82% | 1.842 | 4 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| front-hardware-boards (greybox) | 1 | 590 | 1355.2 | 0.435 | 0 | 47.0 | 39% (9%) | 42% | 0.894 | 7 | 1.19 / 1.38 | #1b2440 #12122e #242e52 |
| shop-store-boards (greybox) | 1 | 734 | 2797.8 | 0.262 | 0 | 28.3 | 47% (21%) | 51% | 1.797 | 8 | 2.53 / 2.53 | #806d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 2581.5 | 0.047 | 0 | 5.1 | 44% (19%) | 53% | 9.419 | 7 | 2.53 / 4.03 | #d1b6a4 #806d6d #52525b |
| front-store-card (greybox) | 1 | 2 | 1121.5 | 0.002 | 0 | 0.2 | 30% (0%) | 22% | 166.077 | 8 | 4.84 / 5.16 | #404049 #c8ad9b #6d241b |
| front-hardware-card (greybox) | 1 | 2 | 1368.5 | 0.001 | 0 | 0.2 | 25% (0%) | 19% | 173.578 | 7 | 1.16 / 1.56 | #52525b #37496d #243752 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 1.2 | 48.0 | 0 | 5184.0 | 75% (58%) | 75% | 0.016 | 3 | 1.45 / 1.45 | #5b2e1b #375280 #2e4064 |
| cups-tray (greybox) | 1 | 732 | 25.2 | 28.99 | 0 | 3130.9 | 55% (20%) | 56% | 0.019 | 3 | 1.43 / 2.08 | #76492e #523724 #371b12 |
| teapot (greybox) | 1 | 148 | 7.0 | 21.143 | 0 | 2283.4 | 92% (63%) | 92% | 0.044 | 14 | 3.68 / 4.57 | #ffa4a4 #804861 #64405b |
| cups-tray-plain (greybox) | 1 | 492 | 25.0 | 19.68 | 0 | 2125.4 | 59% (21%) | 59% | 0.03 | 5 | 1.69 / 2.36 | #a46449 #6d4937 #5b2e40 |
| cups-tray-far (greybox) | 1 | 156 | 25.5 | 6.118 | 0 | 660.7 | 81% (15%) | 71% | 0.132 | 6 | 1.43 / 1.7 | #76492e #523724 #895212 |
| teapot-shelves (greybox) | 1 | 1,848 | 412.0 | 4.485 | 0 | 484.4 | 74% (45%) | 76% | 0.165 | 9 | 3.49 / 3.49 | #2e1b1b #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 337.8 | 2.866 | 0 | 309.5 | 34% (10%) | 34% | 0.12 | 4 | 3.65 / 3.65 | #c8ad9b #644c57 #766d6d |
| front-store-boards (greybox) | 1 | 614 | 4648.8 | 0.132 | 0 | 14.3 | 41% (9%) | 36% | 3.076 | 7 | 1.52 / 3.61 | #766d6d #5b5249 #c8ad9b |
| front-hardware-boards (greybox) | 1 | 590 | 5382.0 | 0.11 | 0 | 11.8 | 43% (9%) | 46% | 3.911 | 7 | 1.19 / 1.38 | #1b2440 #12122e #242e52 |
| cups-tray-card (card) | 1 | 2 | 23.0 | 0.087 | 204.52 | 871.8 | 92% (52%) | 92% | 10.537 | 4 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| shop-store-boards (greybox) | 1 | 734 | 11109.0 | 0.066 | 0 | 7.1 | 47% (21%) | 49% | 7.077 | 8 | 2.53 / 2.53 | #806d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 10294.8 | 0.012 | 0 | 1.3 | 44% (20%) | 53% | 37.067 | 7 | 2.53 / 4.03 | #d1b6a4 #806d6d #52525b |
| front-store-card (greybox) | 1 | 2 | 4414.0 | 0.0 | 0 | 0.0 | 19% (0%) | 31% | 426.727 | 4 | 4.84 / 5.16 | #404049 #c8ad9b #6d241b |
| front-hardware-card (greybox) | 1 | 2 | 5457.0 | 0.0 | 0 | 0.0 | 25% (0%) | 23% | 671.408 | 5 | 1.16 / 5.17 | #52525b #37496d #dbbfad |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 3.0 | 20.0 | 0 | 2160.0 | 93% (60%) | 93% | 0.047 | 8 | 9.88 / 9.88 | #ffedd1 #5b2e1b #244064 |
| cups-tray (greybox) | 1 | 732 | 54.0 | 13.556 | 0 | 1464.0 | 68% (22%) | 63% | 0.051 | 4 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| teapot (greybox) | 1 | 148 | 15.2 | 9.705 | 0 | 1048.1 | 92% (67%) | 92% | 0.094 | 13 | 4.03 / 4.03 | #ffa4a4 #6d495b #804861 |
| cups-tray-plain (greybox) | 1 | 492 | 52.8 | 9.327 | 0 | 1007.3 | 65% (21%) | 62% | 0.069 | 4 | 1.63 / 1.63 | #a46449 #76492e #925237 |
| cups-tray-far (greybox) | 1 | 156 | 54.0 | 2.889 | 0 | 312.0 | 90% (20%) | 82% | 0.313 | 5 | 1.49 / 4.02 | #76492e #5b2e1b #9b9b89 |
| teapot-shelves (greybox) | 1 | 1,848 | 900.2 | 2.053 | 0 | 221.7 | 74% (47%) | 78% | 0.36 | 9 | 3.49 / 3.49 | #2e1b1b #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 757.0 | 1.279 | 0 | 138.1 | 36% (12%) | 35% | 0.284 | 7 | 1.03 / 2.37 | #c8ad9b #bfad92 #766d6d |
| front-store-boards (greybox) | 1 | 614 | 10415.0 | 0.059 | 0 | 6.4 | 41% (9%) | 38% | 6.892 | 8 | 1.52 / 2.08 | #766d6d #5b5249 #9b806d |
| front-hardware-boards (greybox) | 1 | 590 | 12112.2 | 0.049 | 0 | 5.3 | 42% (9%) | 45% | 8.697 | 6 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| cups-tray-card (card) | 1 | 2 | 49.5 | 0.04 | 95.03 | 405.1 | 94% (53%) | 94% | 23.241 | 4 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| shop-store-boards (greybox) | 1 | 734 | 24969.0 | 0.029 | 0 | 3.2 | 46% (21%) | 52% | 15.775 | 8 | 2.53 / 2.53 | #806d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 23093.8 | 0.005 | 0 | 0.6 | 44% (20%) | 52% | 82.723 | 8 | 2.53 / 4.03 | #d1b6a4 #806d6d #52525b |
| front-store-card (greybox) | 1 | 2 | 10057.5 | 0.0 | 0 | 0.0 | 20% (0%) | 31% | 1016.222 | 6 | 1.31 / 6.34 | #404049 #2e2e37 #c8ad9b |
| front-hardware-card (greybox) | 1 | 2 | 12230.8 | 0.0 | 0 | 0.0 | 17% (0%) | 34% | 1055.43 | 6 | 1.16 / 1.33 | #52525b #37496d #404049 |

## Close (48 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 9.8 | 6.154 | 0 | 664.6 | 93% (64%) | 98% | 0.151 | 7 | 1.92 / 13.11 | #375280 #1b2449 #ffedd1 |
| cups-tray (greybox) | 1 | 732 | 219.5 | 3.335 | 0 | 360.2 | 72% (20%) | 67% | 0.217 | 3 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| teapot (greybox) | 1 | 148 | 61.5 | 2.407 | 0 | 259.9 | 89% (65%) | 90% | 0.37 | 9 | 3.51 / 4.57 | #ffa4a4 #765264 #64405b |
| cups-tray-plain (greybox) | 1 | 492 | 215.0 | 2.288 | 0 | 247.1 | 58% (21%) | 58% | 0.253 | 3 | 1.63 / 1.69 | #a46449 #76492e #6d4937 |
| cups-tray-far (greybox) | 1 | 156 | 217.2 | 0.718 | 0 | 77.6 | 91% (19%) | 82% | 1.267 | 4 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| teapot-shelves (greybox) | 1 | 1,848 | 3584.5 | 0.516 | 0 | 55.7 | 81% (46%) | 78% | 1.57 | 9 | 3.49 / 3.49 | #2e1b1b #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 3025.2 | 0.32 | 0 | 34.6 | 35% (11%) | 34% | 1.101 | 5 | 1.03 / 3.59 | #c8ad9b #bfad92 #76492e |
| front-store-boards (greybox) | 1 | 614 | 41309.0 | 0.015 | 0 | 1.6 | 40% (9%) | 38% | 26.75 | 9 | 1.52 / 2.08 | #766d6d #5b5249 #9b806d |
| front-hardware-boards (greybox) | 1 | 590 | 48466.8 | 0.012 | 0 | 1.3 | 43% (9%) | 46% | 35.286 | 7 | 1.16 / 1.27 | #1b2440 #242e52 #243752 |
| cups-tray-card (card) | 1 | 2 | 234.0 | 0.009 | 20.1 | 85.7 | 90% (46%) | 90% | 105.914 | 3 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| shop-store-boards (greybox) | 1 | 734 | 99759.8 | 0.007 | 0 | 0.8 | 49% (21%) | 53% | 66.513 | 8 | 2.53 / 2.53 | #806d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 92393.5 | 0.001 | 0 | 0.1 | 43% (20%) | 52% | 328.252 | 8 | 2.29 / 3.65 | #c8ad9b #806d6d #52525b |
| front-store-card (greybox) | 1 | 2 | 40069.0 | 0.0 | 0 | 0.0 | 21% (0%) | 32% | 4121.494 | 5 | 4.84 / 6.34 | #404049 #c8ad9b #2e2e37 |
| front-hardware-card (greybox) | 1 | 2 | 49190.0 | 0.0 | 0 | 0.0 | 17% (0%) | 20% | 4096.171 | 6 | 1.16 / 1.33 | #52525b #37496d #404049 |

## Macro (96 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 45.8 | 1.311 | 0 | 141.6 | 92% (60%) | 94% | 0.698 | 8 | 1.92 / 1.92 | #375280 #1b2449 #6d3724 |
| cups-tray (greybox) | 1 | 732 | 871.5 | 0.84 | 0 | 90.7 | 70% (20%) | 70% | 0.835 | 3 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| teapot (greybox) | 1 | 148 | 249.2 | 0.594 | 0 | 64.1 | 89% (65%) | 89% | 1.505 | 10 | 3.51 / 4.57 | #ffa4a4 #765264 #64405b |
| cups-tray-plain (greybox) | 1 | 492 | 864.8 | 0.569 | 0 | 61.4 | 60% (21%) | 58% | 1.056 | 4 | 1.63 / 1.69 | #a46449 #76492e #6d4937 |
| cups-tray-far (greybox) | 1 | 156 | 873.8 | 0.179 | 0 | 19.3 | 91% (18%) | 83% | 5.101 | 5 | 1.49 / 7.08 | #76492e #5b2e1b #c8d1a4 |
| teapot-shelves (greybox) | 1 | 1,848 | 14380.8 | 0.129 | 0 | 13.9 | 74% (46%) | 77% | 5.796 | 7 | 3.49 / 3.49 | #2e1b1b #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 12127.5 | 0.08 | 0 | 8.6 | 35% (11%) | 34% | 4.385 | 6 | 1.03 / 2.37 | #c8ad9b #bfad92 #766d6d |
| front-store-boards (greybox) | 1 | 614 | 164451.5 | 0.004 | 0 | 0.4 | 40% (9%) | 36% | 106.168 | 8 | 1.52 / 2.08 | #766d6d #5b5249 #9b806d |
| front-hardware-boards (greybox) | 1 | 590 | 194321.2 | 0.003 | 0 | 0.3 | 43% (9%) | 47% | 142.763 | 6 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| shop-store-boards (greybox) | 1 | 734 | 398567.0 | 0.002 | 0 | 0.2 | 45% (21%) | 50% | 244.137 | 8 | 2.53 / 2.53 | #806d6d #d1b6a4 #d1ad80 |
| cups-tray-card (card) | 1 | 2 | 936.0 | 0.002 | 5.03 | 21.4 | 91% (45%) | 91% | 424.395 | 3 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| front-store-card (greybox) | 1 | 2 | 160611.2 | 0.0 | 0 | 0.0 | 21% (0%) | 33% | 16793.572 | 5 | 4.84 / 6.34 | #404049 #c8ad9b #2e2e37 |
| front-hardware-card (greybox) | 1 | 2 | 196093.8 | 0.0 | 0 | 0.0 | 16% (0%) | 17% | 16180.878 | 6 | 1.16 / 1.33 | #52525b #37496d #404049 |
| shop-store-card (greybox) | 1 | 122 | 369556.5 | 0.0 | 0 | 0.0 | 43% (20%) | 51% | 1305.061 | 8 | 2.29 / 3.65 | #c8ad9b #806d6d #52525b |

## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)

| First | Second | Board (8) | Plan (16) | Room (24) | Close (48) | Macro (96) |
|---|---|---|---|---|---|---|
| front-store-boards | front-store-card | 51% (4%) | 55% (5%) | 56% (4%) | 55% (4%) | 55% (4%) |
| front-hardware-boards | front-hardware-card | 67% (7%) | 68% (5%) | 69% (5%) | 69% (5%) | 69% (5%) |
| shop-store-boards | shop-store-card | 18% (2%) | 18% (2%) | 18% (2%) | 19% (2%) | 20% (3%) |
| cups-tray | cups-tray-far | 64% (28%) | 63% (25%) | 52% (8%) | 49% (9%) | 44% (1%) |
| cups-tray | cups-tray-plain | 86% (26%) | 83% (12%) | 79% (17%) | 72% (3%) | 69% (4%) |
| cups-tray | cups-tray-card | 76% (43%) | 75% (46%) | 74% (42%) | 70% (34%) | 69% (33%) |

## Wood coherence: painted (at macro)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card.

- spread: each kind's median wood colour from the set's median, mean **dE2000 13.9**, worst 32.5; worst pair 59.7
- every wood pixel's spread (L*, a*, b* standard deviation): 21.3, 6.5, 15.0
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 16.5, oak 14.8, walnut 21.1, weathered 8.9, painted 28.1, painted:navy 28.1, painted:oxblood 29.2, painted:cream 8.1, china:blue 24.2, china:rose 23.2, china:sage 15.3, china:mustard 19.7, crust:crumb 12.8, cloth:mustard 19.7, cloth:rose 23.2, cloth:cream 8.1, cloth:sage 15.3, cloth:oxblood 29.2, toon:troll 14.5, toon:troll-face 11.3, toon:teal 22.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 29.6; best fit painted:cream
- per kind: front-store-boards 22.6, front-store-card 2.2, front-hardware-boards 32.5, front-hardware-card 1.6, shop-store-boards 12.7, shop-store-card 11.6

## Wood coherence: china (at macro)

Kinds: teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far.

- spread: each kind's median wood colour from the set's median, mean **dE2000 12.7**, worst 46.4; worst pair 52.5
- every wood pixel's spread (L*, a*, b* standard deviation): 14.9, 5.7, 11.5
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.7, oak 5.6, walnut 1.3, weathered 15.7, painted 27.9, painted:navy 27.9, painted:oxblood 12.1, painted:cream 27.0, china:blue 28.8, china:rose 14.2, china:sage 28.7, china:mustard 12.7, crust:crumb 30.2, cloth:mustard 12.7, cloth:rose 14.2, cloth:cream 27.0, cloth:sage 28.7, cloth:oxblood 12.1, toon:troll 25.1, toon:troll-face 36.3, toon:teal 30.9, toon:lizard 28.7, toon:belly 25.7, toon:dark 12.2; best fit walnut
- per kind: teacup 4.3, teapot 46.4, cups-tray 1.5, cups-tray-plain 9.6, cups-tray-far 1.5

## Wood coherence: walnut (at macro)

Kinds: cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 32.4**, worst 50.4; worst pair 52.4
- every wood pixel's spread (L*, a*, b* standard deviation): 28.4, 6.6, 6.0
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.6, oak 5.6, walnut 3.1, weathered 14.2, painted 33.0, painted:navy 33.0, painted:oxblood 15.4, painted:cream 18.2, china:blue 27.7, china:rose 18.9, china:sage 25.4, china:mustard 10.6, crust:crumb 19.9, cloth:mustard 10.6, cloth:rose 18.9, cloth:cream 18.2, cloth:sage 25.4, cloth:oxblood 15.4, toon:troll 23.3, toon:troll-face 27.5, toon:teal 27.9, toon:lizard 26.7, toon:belly 17.3, toon:dark 12.2; best fit walnut
- per kind: cup-rack 50.4, teapot-shelves 14.3

## Wood coherence: all (at macro)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card, teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far, cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 17.9**, worst 26.3; worst pair 58.4
- every wood pixel's spread (L*, a*, b* standard deviation): 18.5, 7.0, 7.2
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 13.6, oak 14.8, walnut 17.8, weathered 8.2, painted 28.1, painted:navy 28.1, painted:oxblood 28.7, painted:cream 8.1, china:blue 25.2, china:rose 22.8, china:sage 13.9, china:mustard 19.6, crust:crumb 12.8, cloth:mustard 19.6, cloth:rose 22.8, cloth:cream 8.1, cloth:sage 13.9, cloth:oxblood 28.7, toon:troll 11.8, toon:troll-face 11.3, toon:teal 23.6, toon:lizard 20.2, toon:belly 16.1, toon:dark 29.6; best fit painted:cream
- per kind: front-store-boards 21.5, front-store-card 6.6, front-hardware-boards 4.3, front-hardware-card 14.8, shop-store-boards 11.5, shop-store-card 13.9, teacup 26.3, teapot 20.7, cups-tray 24.2, cups-tray-plain 15.2, cups-tray-far 24.2, cup-rack 25.9, teapot-shelves 23.5
