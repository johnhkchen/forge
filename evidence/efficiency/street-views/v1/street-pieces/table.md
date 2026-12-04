# Efficiency: The street's pieces, two ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 1, mid-afternoon, ground floor cut away, toons left out. 1 s.

**Budget (the page's own reading, phone size):** 7,116 triangles drawn of 200,000, 7.2 MB of 70, 8 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Plan | 16 | 6,470 | 42,125 | 0.154 | 42,125 | 0.154 | 17.1 | 17.1 | 0.003 | 7 of 14 |
| Room | 24 | 6,470 | 94,642 | 0.068 | 94,642 | 0.068 | 7.6 | 7.6 | 0.001 | 7 of 14 |
| Close | 48 | 6,470 | 378,500 | 0.017 | 378,500 | 0.017 | 1.9 | 1.9 | 0.0 | 6 of 14 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 2.0 | 30.0 | 0 | 3240.0 | - (-) | - | None | 2 | 1.1 / 1.1 | #5b2e1b #2e4064 |
| teapot (greybox) | 1 | 148 | 10.0 | 14.8 | 0 | 1598.4 | - (-) | - | None | 7 | 2.02 / 3.68 | #b66d80 #ffa4a4 #804861 |
| cups-tray (greybox) | 1 | 732 | 50.0 | 14.64 | 0 | 1581.1 | - (-) | - | None | 5 | 1.43 / 6.4 | #76492e #523724 #e4bfad |
| cups-tray-plain (greybox) | 1 | 492 | 49.0 | 10.041 | 0 | 1084.4 | - (-) | - | None | 5 | 1.69 / 1.77 | #a46449 #6d4937 #76402e |
| cups-tray-far (greybox) | 1 | 156 | 50.0 | 3.12 | 0 | 337.0 | - (-) | - | None | 9 | 1.43 / 1.56 | #76492e #523724 #522e1b |
| teapot-shelves (greybox) | 1 | 1,848 | 724.0 | 2.552 | 0 | 275.7 | - (-) | - | None | 7 | 3.95 / 3.95 | #20100a #a46449 #522e1b |
| cup-rack (greybox) | 1 | 968 | 631.0 | 1.534 | 0 | 165.7 | - (-) | - | None | 3 | 3.65 / 3.65 | #c8ad9b #644c57 #76492e |
| front-store-boards (greybox) | 1 | 614 | 3695.0 | 0.166 | 0 | 17.9 | - (-) | - | None | 8 | 1.74 / 1.74 | #c8ad9b #9b806d #b69b89 |
| front-hardware-boards (greybox) | 1 | 590 | 4427.0 | 0.133 | 0 | 14.4 | - (-) | - | None | 7 | 1.27 / 1.7 | #243752 #1b2440 #37496d |
| shop-store-boards (greybox) | 1 | 734 | 13908.0 | 0.053 | 0 | 5.7 | - (-) | - | None | 6 | 1.09 / 1.92 | #d1b6a4 #d1ad80 #9b806d |
| cups-tray-card (card) | 1 | 2 | 50.0 | 0.04 | 94.08 | 401.0 | - (-) | - | None | 3 | 1.51 / 1.51 | #5b2e1b #2e140f #60202e |
| shop-store-card (greybox) | 1 | 122 | 10214.0 | 0.012 | 0 | 1.3 | - (-) | - | None | 6 | 1.01 / 5.85 | #c8ad9b #d1ad80 #40303d |
| front-store-card (greybox) | 1 | 2 | 2841.0 | 0.001 | 0 | 0.1 | - (-) | - | None | 6 | 5.16 / 6.29 | #c8ad9b #6d241b #dbbfad |
| front-hardware-card (greybox) | 1 | 2 | 5474.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.17 / 6.92 | #37496d #dbbfad #243752 |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 4.0 | 15.0 | 0 | 1620.0 | - (-) | - | None | 3 | 9.18 / 9.88 | #ffedd1 #244064 #5b2e1b |
| teapot (greybox) | 1 | 148 | 21.0 | 7.048 | 0 | 761.1 | - (-) | - | None | 10 | 3.68 / 4.13 | #ffa4a4 #804861 #893740 |
| cups-tray (greybox) | 1 | 732 | 108.0 | 6.778 | 0 | 732.0 | - (-) | - | None | 4 | 1.49 / 1.49 | #76492e #5b2e1b #523724 |
| cups-tray-plain (greybox) | 1 | 492 | 105.0 | 4.686 | 0 | 506.1 | - (-) | - | None | 5 | 1.63 / 1.63 | #a46449 #76492e #895237 |
| cups-tray-far (greybox) | 1 | 156 | 108.0 | 1.444 | 0 | 156.0 | - (-) | - | None | 6 | 1.49 / 4.02 | #76492e #5b2e1b #9b9b89 |
| teapot-shelves (greybox) | 1 | 1,848 | 1571.0 | 1.176 | 0 | 127.0 | - (-) | - | None | 8 | 1.55 / 3.95 | #20100a #522e1b #a46449 |
| cup-rack (greybox) | 1 | 968 | 1430.0 | 0.677 | 0 | 73.1 | - (-) | - | None | 7 | 1.03 / 3.59 | #c8ad9b #bfad92 #76492e |
| front-store-boards (greybox) | 1 | 614 | 8346.0 | 0.074 | 0 | 7.9 | - (-) | - | None | 9 | 1.74 / 1.74 | #9b806d #c8ad9b #b69b89 |
| front-hardware-boards (greybox) | 1 | 590 | 9848.0 | 0.06 | 0 | 6.5 | - (-) | - | None | 7 | 1.27 / 1.7 | #243752 #1b2440 #37496d |
| shop-store-boards (greybox) | 1 | 734 | 31311.0 | 0.023 | 0 | 2.5 | - (-) | - | None | 7 | 1.09 / 1.92 | #d1b6a4 #d1ad80 #9b806d |
| cups-tray-card (card) | 1 | 2 | 110.0 | 0.018 | 42.76 | 182.3 | - (-) | - | None | 3 | 1.51 / 1.67 | #5b2e1b #2e140f #1c0c0a |
| shop-store-card (greybox) | 1 | 122 | 22972.0 | 0.005 | 0 | 0.6 | - (-) | - | None | 8 | 1.01 / 1.22 | #c8ad9b #d1ad80 #dbbfad |
| front-store-card (greybox) | 1 | 2 | 6417.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.16 / 6.29 | #c8ad9b #6d241b #dbbfad |
| front-hardware-card (greybox) | 1 | 2 | 12291.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 1.34 / 6.92 | #37496d #243752 #dbbfad |

## Close (48 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 13.0 | 4.615 | 0 | 498.5 | - (-) | - | None | 5 | 6.82 / 9.88 | #375280 #ffedd1 #5b2e1b |
| teapot (greybox) | 1 | 148 | 85.0 | 1.741 | 0 | 188.0 | - (-) | - | None | 7 | 2.02 / 2.59 | #ffa4a4 #b66d80 #bf4952 |
| cups-tray (greybox) | 1 | 732 | 440.0 | 1.664 | 0 | 179.7 | - (-) | - | None | 4 | 1.49 / 1.49 | #76492e #5b2e1b #375280 |
| cups-tray-plain (greybox) | 1 | 492 | 430.0 | 1.144 | 0 | 123.6 | - (-) | - | None | 7 | 1.63 / 1.69 | #a46449 #76492e #6d4937 |
| cups-tray-far (greybox) | 1 | 156 | 435.0 | 0.359 | 0 | 38.7 | - (-) | - | None | 6 | 1.49 / 7.22 | #76492e #5b2e1b #d1d1a4 |
| teapot-shelves (greybox) | 1 | 1,848 | 6215.0 | 0.297 | 0 | 32.1 | - (-) | - | None | 7 | 2.55 / 2.55 | #a46449 #522e1b #76492e |
| cup-rack (greybox) | 1 | 968 | 5651.0 | 0.171 | 0 | 18.5 | - (-) | - | None | 4 | 1.03 / 3.59 | #c8ad9b #bfad92 #76492e |
| front-store-boards (greybox) | 1 | 614 | 33051.0 | 0.019 | 0 | 2.0 | - (-) | - | None | 9 | 1.74 / 5.16 | #9b806d #c8ad9b #6d241b |
| front-hardware-boards (greybox) | 1 | 590 | 39622.0 | 0.015 | 0 | 1.6 | - (-) | - | None | 7 | 1.27 / 1.7 | #243752 #1b2440 #37496d |
| shop-store-boards (greybox) | 1 | 734 | 125400.0 | 0.006 | 0 | 0.6 | - (-) | - | None | 8 | 1.09 / 1.92 | #d1b6a4 #d1ad80 #9b806d |
| cups-tray-card (card) | 1 | 2 | 440.0 | 0.005 | 10.69 | 45.6 | - (-) | - | None | 5 | 1.51 / 1.67 | #5b2e1b #2e140f #1c0c0a |
| shop-store-card (greybox) | 1 | 122 | 91907.0 | 0.001 | 0 | 0.1 | - (-) | - | None | 8 | 1.01 / 1.22 | #c8ad9b #d1ad80 #dbbfad |
| front-store-card (greybox) | 1 | 2 | 25645.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 5 | 5.16 / 6.29 | #c8ad9b #6d241b #dbbfad |
| front-hardware-card (greybox) | 1 | 2 | 49166.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 6 | 5.17 / 6.92 | #37496d #dbbfad #243752 |

## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)

| First | Second | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|
| front-store-boards | front-store-card | 37% (4%) | 38% (4%) | 36% (3%) |
| front-hardware-boards | front-hardware-card | 42% (4%) | 41% (5%) | 41% (5%) |
| shop-store-boards | shop-store-card | 28% (2%) | 26% (1%) | 26% (2%) |
| cups-tray | cups-tray-far | 60% (25%) | 53% (7%) | 50% (11%) |
| cups-tray | cups-tray-plain | 79% (10%) | 76% (15%) | 73% (2%) |
| cups-tray | cups-tray-card | 46% (8%) | 46% (9%) | 48% (10%) |

## Wood coherence: painted (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card.

- spread: each kind's median wood colour from the set's median, mean **dE2000 18.4**, worst 46.6; worst pair 60.8
- every wood pixel's spread (L*, a*, b* standard deviation): 23.2, 8.7, 16.6
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 13.0, oak 14.8, walnut 21.1, weathered 9.5, painted 32.5, painted:navy 32.5, painted:oxblood 30.2, painted:cream 8.1, china:blue 25.2, china:rose 22.8, china:sage 15.3, china:mustard 15.5, crust:crumb 12.8, cloth:mustard 15.5, cloth:rose 22.8, cloth:cream 8.1, cloth:sage 15.3, cloth:oxblood 30.2, toon:troll 14.5, toon:troll-face 11.3, toon:teal 23.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 29.6; best fit painted:cream
- per kind: front-store-boards 2.5, front-store-card 14.8, front-hardware-boards 46.6, front-hardware-card 41.0, shop-store-boards 2.4, shop-store-card 3.1

## Wood coherence: china (at close)

Kinds: teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far.

- spread: each kind's median wood colour from the set's median, mean **dE2000 8.4**, worst 26.9; worst pair 31.5
- every wood pixel's spread (L*, a*, b* standard deviation): 14.4, 5.6, 11.1
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.7, oak 5.6, walnut 1.3, weathered 15.7, painted 27.9, painted:navy 27.9, painted:oxblood 12.1, painted:cream 27.0, china:blue 28.8, china:rose 14.2, china:sage 28.7, china:mustard 12.7, crust:crumb 30.2, cloth:mustard 12.7, cloth:rose 14.2, cloth:cream 27.0, cloth:sage 28.7, cloth:oxblood 12.1, toon:troll 25.1, toon:troll-face 36.3, toon:teal 30.9, toon:lizard 28.7, toon:belly 25.7, toon:dark 12.2; best fit walnut
- per kind: teacup 5.1, teapot 26.9, cups-tray 0.0, cups-tray-plain 9.9, cups-tray-far 0.0

## Wood coherence: walnut (at close)

Kinds: cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 32.4**, worst 50.4; worst pair 52.4
- every wood pixel's spread (L*, a*, b* standard deviation): 28.7, 6.5, 6.2
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.6, oak 5.6, walnut 3.1, weathered 14.2, painted 33.0, painted:navy 33.0, painted:oxblood 15.4, painted:cream 18.2, china:blue 27.7, china:rose 18.9, china:sage 25.4, china:mustard 10.6, crust:crumb 19.9, cloth:mustard 10.6, cloth:rose 18.9, cloth:cream 18.2, cloth:sage 25.4, cloth:oxblood 15.4, toon:troll 23.3, toon:troll-face 27.5, toon:teal 27.9, toon:lizard 26.7, toon:belly 17.3, toon:dark 12.2; best fit walnut
- per kind: cup-rack 50.4, teapot-shelves 14.3

## Wood coherence: all (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card, teacup, teapot, cups-tray, cups-tray-plain, cups-tray-far, cup-rack, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 19.0**, worst 30.4; worst pair 58.4
- every wood pixel's spread (L*, a*, b* standard deviation): 21.3, 9.6, 7.9
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 8.7, oak 14.1, walnut 17.2, weathered 8.9, painted 36.9, painted:navy 36.9, painted:oxblood 28.7, painted:cream 6.3, china:blue 25.2, china:rose 22.8, china:sage 15.3, china:mustard 12.7, crust:crumb 7.8, cloth:mustard 12.7, cloth:rose 22.8, cloth:cream 6.3, cloth:sage 15.3, cloth:oxblood 28.7, toon:troll 14.5, toon:troll-face 11.3, toon:teal 24.5, toon:lizard 18.9, toon:belly 13.5, toon:dark 29.6; best fit painted:cream
- per kind: front-store-boards 16.8, front-store-card 30.4, front-hardware-boards 3.0, front-hardware-card 23.4, shop-store-boards 16.1, shop-store-card 17.2, teacup 21.3, teapot 22.7, cups-tray 18.9, cups-tray-plain 9.9, cups-tray-far 18.9, cup-rack 30.4, teapot-shelves 18.3
