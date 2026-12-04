# Efficiency: The street's pieces, two ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 0, mid-afternoon, ground floor cut away, toons left out. 1 s.

**Budget (the page's own reading, phone size):** 7,116 triangles drawn of 200,000, 7.2 MB of 70, 8 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Plan | 16 | 6,470 | 42,831 | 0.151 | 42,831 | 0.151 | 16.8 | 16.8 | 0.003 | 7 of 14 |
| Room | 24 | 6,470 | 96,089 | 0.067 | 96,089 | 0.067 | 7.5 | 7.5 | 0.001 | 7 of 14 |
| Close | 48 | 6,470 | 384,094 | 0.017 | 384,094 | 0.017 | 1.9 | 1.9 | 0.0 | 6 of 14 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 2.0 | 30.0 | 0 | 3240.0 | - (-) | - | None | 2 | 1.45 / 1.45 | #375280 #5b2e1b |
| teapot (greybox) | 1 | 148 | 8.0 | 18.5 | 0 | 1998.0 | - (-) | - | None | 7 | 4.57 / 4.57 | #64405b #ffa4a4 #765264 |
| cups-tray (greybox) | 1 | 732 | 51.0 | 14.353 | 0 | 1550.1 | - (-) | - | None | 6 | 1.43 / 2.36 | #76492e #523724 #241212 |
| cups-tray-plain (greybox) | 1 | 492 | 51.0 | 9.647 | 0 | 1041.9 | - (-) | - | None | 7 | 1.69 / 2.36 | #a46449 #6d4937 #5b2e40 |
| cups-tray-far (greybox) | 1 | 156 | 52.0 | 3.0 | 0 | 324.0 | - (-) | - | None | 7 | 1.43 / 2.36 | #76492e #523724 #241212 |
| teapot-shelves (greybox) | 1 | 1,848 | 724.0 | 2.552 | 0 | 275.7 | - (-) | - | None | 6 | 3.84 / 3.84 | #241212 #a46449 #37201f |
| cup-rack (greybox) | 1 | 968 | 629.0 | 1.539 | 0 | 166.2 | - (-) | - | None | 3 | 3.65 / 3.65 | #c8ad9b #644c57 #76492e |
| front-store-boards (greybox) | 1 | 614 | 2659.0 | 0.231 | 0 | 24.9 | - (-) | - | None | 9 | 1.74 / 1.74 | #c8ad9b #9b806d #b69b89 |
| front-hardware-boards (greybox) | 1 | 590 | 5615.0 | 0.105 | 0 | 11.3 | - (-) | - | None | 9 | 1.34 / 1.7 | #243752 #37496d #1b2440 |
| shop-store-boards (greybox) | 1 | 734 | 10829.0 | 0.068 | 0 | 7.3 | - (-) | - | None | 7 | 1.32 / 1.86 | #806d6d #9b806d #b69b89 |
| cups-tray-card (card) | 1 | 2 | 50.0 | 0.04 | 94.08 | 401.0 | - (-) | - | None | 5 | 1.25 / 1.51 | #5b2e1b #40241b #2e140f |
| shop-store-card (greybox) | 1 | 122 | 13414.0 | 0.009 | 0 | 1.0 | - (-) | - | None | 7 | 2.37 / 6.34 | #766d6d #c8ad9b #2e2e37 |
| front-store-card (greybox) | 1 | 2 | 3273.0 | 0.001 | 0 | 0.1 | - (-) | - | None | 7 | 5.16 / 6.29 | #c8ad9b #6d241b #dbbfad |
| front-hardware-card (greybox) | 1 | 2 | 5474.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.17 / 6.92 | #37496d #dbbfad #243752 |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 4.0 | 15.0 | 0 | 1620.0 | - (-) | - | None | 4 | 3.4 / 3.4 | #767680 #122449 #404976 |
| teapot (greybox) | 1 | 148 | 18.0 | 8.222 | 0 | 888.0 | - (-) | - | None | 11 | 3.51 / 3.51 | #765264 #ffa4a4 #bf7680 |
| cups-tray (greybox) | 1 | 732 | 108.0 | 6.778 | 0 | 732.0 | - (-) | - | None | 5 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| cups-tray-plain (greybox) | 1 | 492 | 106.0 | 4.642 | 0 | 501.3 | - (-) | - | None | 6 | 1.63 / 2.31 | #a46449 #76492e #374037 |
| cups-tray-far (greybox) | 1 | 156 | 108.0 | 1.444 | 0 | 156.0 | - (-) | - | None | 5 | 1.49 / 4.02 | #76492e #5b2e1b #9b9b89 |
| teapot-shelves (greybox) | 1 | 1,848 | 1539.0 | 1.201 | 0 | 129.7 | - (-) | - | None | 6 | 3.84 / 3.84 | #241212 #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 1399.0 | 0.692 | 0 | 74.7 | - (-) | - | None | 6 | 1.03 / 3.59 | #c8ad9b #bfad92 #76492e |
| front-store-boards (greybox) | 1 | 614 | 5729.0 | 0.107 | 0 | 11.6 | - (-) | - | None | 9 | 1.74 / 5.16 | #9b806d #c8ad9b #6d241b |
| front-hardware-boards (greybox) | 1 | 590 | 12759.0 | 0.046 | 0 | 5.0 | - (-) | - | None | 10 | 1.27 / 1.7 | #243752 #1b2440 #37496d |
| shop-store-boards (greybox) | 1 | 734 | 24374.0 | 0.03 | 0 | 3.3 | - (-) | - | None | 6 | 1.32 / 1.86 | #806d6d #9b806d #b69b89 |
| cups-tray-card (card) | 1 | 2 | 110.0 | 0.018 | 42.76 | 182.3 | - (-) | - | None | 4 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| shop-store-card (greybox) | 1 | 122 | 30167.0 | 0.004 | 0 | 0.4 | - (-) | - | None | 7 | 2.37 / 6.16 | #766d6d #c8ad9b #372e37 |
| front-store-card (greybox) | 1 | 2 | 7497.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 7 | 1.22 / 6.29 | #c8ad9b #dbbfad #6d241b |
| front-hardware-card (greybox) | 1 | 2 | 12171.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 1.34 / 6.92 | #37496d #243752 #dbbfad |

## Close (48 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 13.0 | 4.615 | 0 | 498.5 | - (-) | - | None | 6 | 13.11 / 13.11 | #1b2449 #ffedd1 #375280 |
| teapot (greybox) | 1 | 148 | 78.0 | 1.897 | 0 | 204.9 | - (-) | - | None | 8 | 3.51 / 4.57 | #765264 #ffa4a4 #64405b |
| cups-tray (greybox) | 1 | 732 | 438.0 | 1.671 | 0 | 180.5 | - (-) | - | None | 5 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| cups-tray-plain (greybox) | 1 | 492 | 430.0 | 1.144 | 0 | 123.6 | - (-) | - | None | 6 | 1.63 / 1.69 | #a46449 #76492e #6d4937 |
| cups-tray-far (greybox) | 1 | 156 | 434.0 | 0.359 | 0 | 38.8 | - (-) | - | None | 4 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| teapot-shelves (greybox) | 1 | 1,848 | 6301.0 | 0.293 | 0 | 31.7 | - (-) | - | None | 7 | 3.84 / 3.84 | #241212 #a46449 #76492e |
| cup-rack (greybox) | 1 | 968 | 5650.0 | 0.171 | 0 | 18.5 | - (-) | - | None | 4 | 1.03 / 3.59 | #c8ad9b #bfad92 #76492e |
| front-store-boards (greybox) | 1 | 614 | 21788.0 | 0.028 | 0 | 3.0 | - (-) | - | None | 8 | 2.97 / 4.19 | #9b806d #6d241b #b69b89 |
| front-hardware-boards (greybox) | 1 | 590 | 50862.0 | 0.012 | 0 | 1.3 | - (-) | - | None | 11 | 1.27 / 1.7 | #243752 #1b2440 #37496d |
| shop-store-boards (greybox) | 1 | 734 | 98040.0 | 0.007 | 0 | 0.8 | - (-) | - | None | 6 | 1.32 / 1.86 | #806d6d #9b806d #b69b89 |
| cups-tray-card (card) | 1 | 2 | 440.0 | 0.005 | 10.69 | 45.6 | - (-) | - | None | 4 | 1.25 / 1.62 | #5b2e1b #40241b #20100f |
| shop-store-card (greybox) | 1 | 122 | 120525.0 | 0.001 | 0 | 0.1 | - (-) | - | None | 6 | 2.37 / 6.16 | #766d6d #c8ad9b #372e37 |
| front-store-card (greybox) | 1 | 2 | 29829.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.16 / 6.29 | #c8ad9b #6d241b #dbbfad |
| front-hardware-card (greybox) | 1 | 2 | 49266.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.17 / 6.92 | #37496d #dbbfad #243752 |

## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)

| First | Second | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|
| front-store-boards | front-store-card | 39% (4%) | 39% (3%) | 37% (4%) |
| front-hardware-boards | front-hardware-card | 39% (2%) | 40% (6%) | 40% (4%) |
| shop-store-boards | shop-store-card | 26% (2%) | 27% (2%) | 28% (2%) |
| cups-tray | cups-tray-far | 64% (22%) | 52% (9%) | 51% (7%) |
| cups-tray | cups-tray-plain | 87% (11%) | 82% (22%) | 71% (3%) |
| cups-tray | cups-tray-card | 67% (2%) | 64% (10%) | 59% (10%) |

## Wood coherence: painted (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card.

- spread: each kind's median wood colour from the set's median, mean **dE2000 19.7**, worst 46.5; worst pair 60.7
- every wood pixel's spread (L*, a*, b* standard deviation): 25.0, 8.4, 16.5
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 11.3, oak 14.8, walnut 26.2, weathered 8.9, painted 32.5, painted:navy 32.5, painted:oxblood 30.2, painted:cream 8.1, china:blue 25.2, china:rose 22.8, china:sage 15.3, china:mustard 14.6, crust:crumb 12.8, cloth:mustard 14.6, cloth:rose 22.8, cloth:cream 8.1, cloth:sage 15.3, cloth:oxblood 30.2, toon:troll 15.5, toon:troll-face 13.8, toon:teal 24.5, toon:lizard 21.1, toon:belly 16.1, toon:dark 24.0; best fit painted:cream
- per kind: front-store-boards 2.5, front-store-card 14.8, front-hardware-boards 46.5, front-hardware-card 41.0, shop-store-boards 0.0, shop-store-card 13.1

## Wood coherence: china (at close)

Kinds: teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far.

- spread: each kind's median wood colour from the set's median, mean **dE2000 14.9**, worst 50.0; worst pair 55.5
- every wood pixel's spread (L*, a*, b* standard deviation): 14.3, 5.5, 11.1
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.7, oak 5.6, walnut 1.3, weathered 15.7, painted 27.9, painted:navy 27.9, painted:oxblood 11.5, painted:cream 27.0, china:blue 28.8, china:rose 14.2, china:sage 28.9, china:mustard 12.7, crust:crumb 30.2, cloth:mustard 12.7, cloth:rose 14.2, cloth:cream 27.0, cloth:sage 28.9, cloth:oxblood 11.5, toon:troll 25.1, toon:troll-face 36.3, toon:teal 30.9, toon:lizard 29.4, toon:belly 25.7, toon:dark 12.2; best fit walnut
- per kind: teacup 11.8, teapot 50.0, cups-tray 1.5, cups-tray-plain 9.6, cups-tray-far 1.5

## Wood coherence: walnut (at close)

Kinds: cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 32.4**, worst 50.4; worst pair 52.4
- every wood pixel's spread (L*, a*, b* standard deviation): 28.5, 6.5, 6.0
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.6, oak 5.6, walnut 3.1, weathered 14.2, painted 33.0, painted:navy 33.0, painted:oxblood 15.4, painted:cream 18.2, china:blue 27.7, china:rose 18.9, china:sage 25.4, china:mustard 10.6, crust:crumb 19.9, cloth:mustard 10.6, cloth:rose 18.9, cloth:cream 18.2, cloth:sage 25.4, cloth:oxblood 15.4, toon:troll 23.3, toon:troll-face 27.5, toon:teal 27.9, toon:lizard 26.7, toon:belly 17.3, toon:dark 12.2; best fit walnut
- per kind: cup-rack 50.4, teapot-shelves 14.3

## Wood coherence: all (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card, teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far, cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 20.3**, worst 29.8; worst pair 57.9
- every wood pixel's spread (L*, a*, b* standard deviation): 23.4, 9.4, 7.4
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 8.7, oak 14.1, walnut 19.0, weathered 8.9, painted 36.9, painted:navy 36.9, painted:oxblood 28.7, painted:cream 6.3, china:blue 25.2, china:rose 22.8, china:sage 13.9, china:mustard 12.7, crust:crumb 7.8, cloth:mustard 12.7, cloth:rose 22.8, cloth:cream 6.3, cloth:sage 13.9, cloth:oxblood 28.7, toon:troll 11.8, toon:troll-face 11.3, toon:teal 24.5, toon:lizard 18.9, toon:belly 13.5, toon:dark 29.6; best fit painted:cream
- per kind: front-store-boards 16.4, front-store-card 29.8, front-hardware-boards 1.5, front-hardware-card 23.2, shop-store-boards 12.9, shop-store-card 28.1, teacup 21.6, teapot 28.3, cups-tray 20.4, cups-tray-plain 12.2, cups-tray-far 20.4, cup-rack 29.8, teapot-shelves 19.7
