# Efficiency: The street's pieces, two ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 3, mid-afternoon, ground floor cut away, toons left out. 1 s.

**Budget (the page's own reading, phone size):** 7,116 triangles drawn of 200,000, 7.2 MB of 70, 8 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Plan | 16 | 6,470 | 40,656 | 0.159 | 40,656 | 0.159 | 17.7 | 17.7 | 0.002 | 1 of 14 |
| Room | 24 | 6,470 | 91,370 | 0.071 | 91,370 | 0.071 | 7.9 | 7.9 | 0.001 | 1 of 14 |
| Close | 48 | 6,470 | 363,924 | 0.018 | 363,924 | 0.018 | 2.0 | 2.0 | 0.0 | 1 of 14 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teapot-shelves (greybox) | 1 | 1,848 | 200.0 | 9.24 | 0 | 997.9 | - (-) | - | None | 5 | 1.18 / 4.1 | #2e1b1b #170c0f #a46449 |
| front-hardware-boards (greybox) | 1 | 590 | 5779.0 | 0.102 | 0 | 11.0 | - (-) | - | None | 5 | 1.19 / 1.38 | #1b2440 #12122e #242e52 |
| front-store-boards (greybox) | 1 | 614 | 6159.0 | 0.1 | 0 | 10.8 | - (-) | - | None | 2 | 1.52 / 2.26 | #766d6d #5b5249 #5b2e1b |
| shop-store-boards (greybox) | 1 | 734 | 7873.0 | 0.093 | 0 | 10.1 | - (-) | - | None | 4 | 1.49 / 1.49 | #806d6d #69505c #6d6464 |
| cups-tray-card (card) | 1 | 2 | 50.0 | 0.04 | 94.08 | 401.0 | - (-) | - | None | 5 | 1.3 / 1.31 | #40241b #20100f #1b1209 |
| shop-store-card (greybox) | 1 | 122 | 9341.0 | 0.013 | 0 | 1.4 | - (-) | - | None | 4 | 1.59 / 1.59 | #806d6d #52525b #69505c |
| front-store-card (greybox) | 1 | 2 | 5814.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.63 / 1.63 | #404049 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 5440.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.95 / 1.95 | #52525b #292433 |
| teacup (greybox) | 1 | 60 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot (greybox) | 1 | 148 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cup-rack (greybox) | 1 | 968 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teapot-shelves (greybox) | 1 | 1,848 | 491.0 | 3.764 | 0 | 406.5 | - (-) | - | None | 5 | 1.18 / 4.1 | #2e1b1b #170c0f #a46449 |
| front-hardware-boards (greybox) | 1 | 590 | 12862.0 | 0.046 | 0 | 5.0 | - (-) | - | None | 4 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| front-store-boards (greybox) | 1 | 614 | 13856.0 | 0.044 | 0 | 4.8 | - (-) | - | None | 4 | 1.52 / 1.74 | #766d6d #5b5249 #524949 |
| shop-store-boards (greybox) | 1 | 734 | 17639.0 | 0.042 | 0 | 4.5 | - (-) | - | None | 5 | 1.18 / 1.56 | #806d6d #6d6464 #5b5252 |
| cups-tray-card (card) | 1 | 2 | 110.0 | 0.018 | 42.76 | 182.3 | - (-) | - | None | 5 | 1.3 / 1.62 | #40241b #20100f #5b2e1b |
| shop-store-card (greybox) | 1 | 122 | 20963.0 | 0.006 | 0 | 0.6 | - (-) | - | None | 7 | 1.59 / 1.59 | #806d6d #52525b #5b5252 |
| front-store-card (greybox) | 1 | 2 | 13158.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.31 / 1.63 | #404049 #2e2e37 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 12291.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.33 / 1.95 | #52525b #404049 #292433 |
| teacup (greybox) | 1 | 60 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot (greybox) | 1 | 148 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cup-rack (greybox) | 1 | 968 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Close (48 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teapot-shelves (greybox) | 1 | 1,848 | 1822.0 | 1.014 | 0 | 109.5 | - (-) | - | None | 4 | 1.18 / 4.1 | #2e1b1b #170c0f #a46449 |
| front-store-boards (greybox) | 1 | 614 | 55075.0 | 0.011 | 0 | 1.2 | - (-) | - | None | 4 | 1.52 / 1.52 | #766d6d #5b5249 #645b5b |
| front-hardware-boards (greybox) | 1 | 590 | 51690.0 | 0.011 | 0 | 1.2 | - (-) | - | None | 5 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| shop-store-boards (greybox) | 1 | 734 | 69216.0 | 0.011 | 0 | 1.1 | - (-) | - | None | 5 | 1.56 / 1.56 | #806d6d #5b5252 #6d6464 |
| cups-tray-card (card) | 1 | 2 | 440.0 | 0.005 | 10.69 | 45.6 | - (-) | - | None | 6 | 1.25 / 1.62 | #40241b #5b2e1b #20100f |
| shop-store-card (greybox) | 1 | 122 | 83987.0 | 0.001 | 0 | 0.2 | - (-) | - | None | 7 | 1.59 / 1.59 | #806d6d #52525b #5b5252 |
| front-store-card (greybox) | 1 | 2 | 52530.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.31 / 1.63 | #404049 #2e2e37 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 49164.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.33 / 1.95 | #52525b #404049 #292433 |
| teacup (greybox) | 1 | 60 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot (greybox) | 1 | 148 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cup-rack (greybox) | 1 | 968 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)

| First | Second | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|
| front-store-boards | front-store-card | 73% (6%) | 73% (5%) | 74% (5%) |
| front-hardware-boards | front-hardware-card | 96% (6%) | 96% (4%) | 97% (5%) |
| shop-store-boards | shop-store-card | 9% (2%) | 10% (2%) | 11% (3%) |
| cups-tray | cups-tray-far | 68% (25%) | 47% (9%) | 48% (8%) |
| cups-tray | cups-tray-plain | 83% (15%) | 76% (15%) | 68% (2%) |
| cups-tray | cups-tray-card | 75% (10%) | 64% (10%) | 66% (14%) |

## Wood coherence: painted (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card.

- spread: each kind's median wood colour from the set's median, mean **dE2000 14.7**, worst 34.8; worst pair 60.7
- every wood pixel's spread (L*, a*, b* standard deviation): 18.8, 2.9, 13.1
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 16.5, oak 14.8, walnut 21.1, weathered 3.1, painted 25.3, painted:navy 25.3, painted:oxblood 29.2, painted:cream 8.1, china:blue 24.2, china:rose 23.2, china:sage 15.3, china:mustard 19.7, crust:crumb 12.8, cloth:mustard 19.7, cloth:rose 23.2, cloth:cream 8.1, cloth:sage 15.3, cloth:oxblood 29.2, toon:troll 14.5, toon:troll-face 13.8, toon:teal 22.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 24.0; best fit weathered
- per kind: front-store-boards 22.6, front-store-card 4.3, front-hardware-boards 34.8, front-hardware-card 11.5, shop-store-boards 3.5, shop-store-card 11.4

## Wood coherence: walnut (at close)

Kinds: teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 0.0**, worst 0.0; worst pair 0
- every wood pixel's spread (L*, a*, b* standard deviation): 9.1, 2.4, 5.9
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 5.1, oak 5.6, walnut 1.3, weathered 15.7, painted 27.9, painted:navy 27.9, painted:oxblood 11.5, painted:cream 27.0, china:blue 28.8, china:rose 14.0, china:sage 28.9, china:mustard 12.7, crust:crumb 30.2, cloth:mustard 12.7, cloth:rose 14.0, cloth:cream 27.0, cloth:sage 28.9, cloth:oxblood 11.5, toon:troll 25.4, toon:troll-face 36.3, toon:teal 30.9, toon:lizard 29.4, toon:belly 25.7, toon:dark 12.2; best fit walnut
- per kind: teapot-shelves 0.0

## Wood coherence: all (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card, teapot-shelves.

- spread: each kind's median wood colour from the set's median, mean **dE2000 12.9**, worst 24.9; worst pair 49.1
- every wood pixel's spread (L*, a*, b* standard deviation): 14.9, 2.5, 5.8
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 16.5, oak 14.8, walnut 17.8, weathered 3.1, painted 28.1, painted:navy 28.1, painted:oxblood 28.7, painted:cream 8.1, china:blue 24.2, china:rose 23.2, china:sage 13.9, china:mustard 19.7, crust:crumb 12.8, cloth:mustard 19.7, cloth:rose 23.2, cloth:cream 8.1, cloth:sage 13.9, cloth:oxblood 28.7, toon:troll 11.8, toon:troll-face 11.3, toon:teal 22.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 29.6; best fit weathered
- per kind: front-store-boards 22.8, front-store-card 0.9, front-hardware-boards 17.4, front-hardware-card 12.1, shop-store-boards 0.0, shop-store-card 11.9, teapot-shelves 24.9
