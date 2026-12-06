# Efficiency: The street's pieces, two ways, front to the south

Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views 2, mid-afternoon, ground floor cut away, toons left out. 1 s.

**Budget (the page's own reading, phone size):** 7,116 triangles drawn of 200,000, 7.2 MB of 70, 8 draws of 40.

## The level, zoom by zoom

| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |
|---|---|---|---|---|---|---|---|---|---|---|
| Plan | 16 | 6,470 | 43,095 | 0.15 | 43,095 | 0.15 | 16.7 | 16.7 | 0.003 | 3 of 14 |
| Room | 24 | 6,470 | 97,087 | 0.067 | 97,087 | 0.067 | 7.4 | 7.4 | 0.001 | 3 of 14 |
| Close | 48 | 6,470 | 388,885 | 0.017 | 388,885 | 0.017 | 1.8 | 1.8 | 0.0 | 3 of 14 |

## Plan (16 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 1.0 | 60.0 | 0 | 6480.0 | - (-) | - | None | 1 | 1.0 / 1.0 | #5b2e1b |
| teapot (greybox) | 1 | 148 | 10.0 | 14.8 | 0 | 1598.4 | - (-) | - | None | 9 | 2.26 / 2.26 | #64405b #b66d80 #b64049 |
| cup-rack (greybox) | 1 | 968 | 91.0 | 10.637 | 0 | 1148.8 | - (-) | - | None | 3 | 2.49 / 2.49 | #766d6d #3b303d #806061 |
| front-hardware-boards (greybox) | 1 | 590 | 5707.0 | 0.103 | 0 | 11.2 | - (-) | - | None | 5 | 1.19 / 1.38 | #1b2440 #12122e #242e52 |
| front-store-boards (greybox) | 1 | 614 | 6082.0 | 0.101 | 0 | 10.9 | - (-) | - | None | 2 | 1.52 / 2.26 | #766d6d #5b5249 #5b2e1b |
| shop-store-boards (greybox) | 1 | 734 | 11826.0 | 0.062 | 0 | 6.7 | - (-) | - | None | 6 | 1.09 / 2.62 | #d1b6a4 #d1ad80 #766d6d |
| shop-store-card (greybox) | 1 | 122 | 8210.0 | 0.015 | 0 | 1.6 | - (-) | - | None | 6 | 4.03 / 6.4 | #d1b6a4 #52525b #40303d |
| front-store-card (greybox) | 1 | 2 | 5728.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.63 / 1.63 | #404049 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 5440.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.95 / 1.95 | #52525b #292433 |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot-shelves (greybox) | 1 | 1,848 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-card (card) | 1 | 2 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Room (24 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 4.0 | 15.0 | 0 | 1620.0 | - (-) | - | None | 4 | 5.67 / 6.82 | #645b64 #ffedd1 #375280 |
| teapot (greybox) | 1 | 148 | 22.0 | 6.727 | 0 | 726.5 | - (-) | - | None | 14 | 1.14 / 2.75 | #6d495b #64405b #bf8089 |
| cup-rack (greybox) | 1 | 968 | 199.0 | 4.864 | 0 | 525.3 | - (-) | - | None | 2 | 1.02 / 2.49 | #766d6d #80686b #3b303d |
| front-store-boards (greybox) | 1 | 614 | 13729.0 | 0.045 | 0 | 4.8 | - (-) | - | None | 4 | 1.52 / 1.74 | #766d6d #5b5249 #524949 |
| front-hardware-boards (greybox) | 1 | 590 | 12980.0 | 0.045 | 0 | 4.9 | - (-) | - | None | 4 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| shop-store-boards (greybox) | 1 | 734 | 26552.0 | 0.028 | 0 | 3.0 | - (-) | - | None | 7 | 2.62 / 2.62 | #766d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 18273.0 | 0.007 | 0 | 0.7 | - (-) | - | None | 8 | 4.03 / 4.03 | #d1b6a4 #52525b #806d6d |
| front-store-card (greybox) | 1 | 2 | 13158.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.31 / 1.63 | #404049 #2e2e37 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 12170.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.33 / 1.95 | #52525b #404049 #292433 |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot-shelves (greybox) | 1 | 1,848 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-card (card) | 1 | 2 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Close (48 px/m): per kind

| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| teacup (greybox) | 1 | 60 | 13.0 | 4.615 | 0 | 498.5 | - (-) | - | None | 6 | 13.11 / 13.11 | #1b2449 #ffedd1 #375280 |
| teapot (greybox) | 1 | 148 | 83.0 | 1.783 | 0 | 192.6 | - (-) | - | None | 11 | 4.03 / 4.03 | #6d495b #ffa4a4 #bf8089 |
| cup-rack (greybox) | 1 | 968 | 800.0 | 1.21 | 0 | 130.7 | - (-) | - | None | 3 | 1.02 / 2.53 | #766d6d #80686b #37303d |
| front-store-boards (greybox) | 1 | 614 | 55322.0 | 0.011 | 0 | 1.2 | - (-) | - | None | 4 | 1.52 / 1.52 | #766d6d #5b5249 #645b5b |
| front-hardware-boards (greybox) | 1 | 590 | 51693.0 | 0.011 | 0 | 1.2 | - (-) | - | None | 5 | 1.16 / 1.38 | #1b2440 #242e52 #12122e |
| shop-store-boards (greybox) | 1 | 734 | 106383.0 | 0.007 | 0 | 0.7 | - (-) | - | None | 7 | 2.62 / 2.62 | #766d6d #d1b6a4 #d1ad80 |
| shop-store-card (greybox) | 1 | 122 | 73155.0 | 0.002 | 0 | 0.2 | - (-) | - | None | 8 | 4.03 / 4.03 | #d1b6a4 #52525b #806d6d |
| front-store-card (greybox) | 1 | 2 | 52272.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.31 / 1.63 | #404049 #2e2e37 #201c29 |
| front-hardware-card (greybox) | 1 | 2 | 49164.0 | 0.0 | 0 | 0.0 | - (-) | - | None | 2 | 1.33 / 1.95 | #52525b #404049 #292433 |
| cups-tray (greybox) | 1 | 732 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-plain (greybox) | 1 | 492 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-far (greybox) | 1 | 156 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| teapot-shelves (greybox) | 1 | 1,848 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |
| cups-tray-card (card) | 1 | 2 | 0.0 | None | 0 | None | - (-) | - | None | 0 | 1.0 / 1.0 |  |

## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)

| First | Second | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|
| front-store-boards | front-store-card | 73% (6%) | 72% (4%) | 74% (6%) |
| front-hardware-boards | front-hardware-card | 95% (7%) | 98% (6%) | 98% (5%) |
| shop-store-boards | shop-store-card | 9% (2%) | 12% (3%) | 12% (2%) |
| cups-tray | cups-tray-far | 60% (27%) | 54% (10%) | 48% (11%) |
| cups-tray | cups-tray-plain | 84% (12%) | 81% (16%) | 77% (2%) |
| cups-tray | cups-tray-card | 64% (14%) | 58% (7%) | 58% (9%) |

## Wood coherence: painted (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card.

- spread: each kind's median wood colour from the set's median, mean **dE2000 13.1**, worst 45.3; worst pair 60.7
- every wood pixel's spread (L*, a*, b* standard deviation): 17.5, 2.9, 13.3
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 16.5, oak 14.8, walnut 21.1, weathered 3.1, painted 28.1, painted:navy 28.1, painted:oxblood 29.2, painted:cream 8.1, china:blue 24.2, china:rose 23.2, china:sage 15.3, china:mustard 19.7, crust:crumb 12.8, cloth:mustard 19.7, cloth:rose 23.2, cloth:cream 8.1, cloth:sage 15.3, cloth:oxblood 29.2, toon:troll 14.5, toon:troll-face 11.3, toon:teal 22.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 29.6; best fit weathered
- per kind: front-store-boards 13.7, front-store-card 12.3, front-hardware-boards 45.3, front-hardware-card 0.2, shop-store-boards 7.2, shop-store-card 0.2

## Wood coherence: china (at close)

Kinds: teacup, teapot.

- spread: each kind's median wood colour from the set's median, mean **dE2000 13.2**, worst 26.3; worst pair 26.3
- every wood pixel's spread (L*, a*, b* standard deviation): 20.8, 14.8, 3.7
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 12.6, oak 15.6, walnut 18.2, weathered 6.2, painted 31.8, painted:navy 31.8, painted:oxblood 12.9, painted:cream 10.1, china:blue 17.3, china:rose 14.2, china:sage 14.6, china:mustard 15.6, crust:crumb 11.4, cloth:mustard 15.6, cloth:rose 14.2, cloth:cream 10.1, cloth:sage 14.6, cloth:oxblood 12.9, toon:troll 15.7, toon:troll-face 12.7, toon:teal 23.4, toon:lizard 23.0, toon:belly 16.1, toon:dark 27.5; best fit weathered
- per kind: teacup 0.0, teapot 26.3

## Wood coherence: walnut (at close)

Kinds: cup-rack.

- spread: each kind's median wood colour from the set's median, mean **dE2000 0.0**, worst 0.0; worst pair 0
- every wood pixel's spread (L*, a*, b* standard deviation): 1.4, 1.4, 0.6
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 7.6, oak 14.1, walnut 29.7, weathered 8.9, painted 42.5, painted:navy 42.5, painted:oxblood 38.8, painted:cream 1.1, china:blue 25.2, china:rose 22.8, china:sage 9.0, china:mustard 9.4, crust:crumb 2.9, cloth:mustard 9.4, cloth:rose 22.8, cloth:cream 1.1, cloth:sage 9.0, cloth:oxblood 38.8, toon:troll 11.8, toon:troll-face 6.2, toon:teal 24.5, toon:lizard 17.2, toon:belly 6.1, toon:dark 42.9; best fit painted:cream
- per kind: cup-rack 0.0

## Wood coherence: all (at close)

Kinds: front-store-boards, front-store-card, front-hardware-boards, front-hardware-card, shop-store-boards, shop-store-card, teacup, teapot, cup-rack.

- spread: each kind's median wood colour from the set's median, mean **dE2000 14.4**, worst 40.4; worst pair 57.6
- every wood pixel's spread (L*, a*, b* standard deviation): 12.9, 2.5, 6.6
- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): pine 16.5, oak 14.8, walnut 17.8, weathered 3.1, painted 28.1, painted:navy 28.1, painted:oxblood 30.2, painted:cream 8.1, china:blue 24.2, china:rose 23.2, china:sage 13.9, china:mustard 19.7, crust:crumb 12.8, cloth:mustard 19.7, cloth:rose 23.2, cloth:cream 8.1, cloth:sage 13.9, cloth:oxblood 30.2, toon:troll 11.8, toon:troll-face 11.0, toon:teal 22.7, toon:lizard 21.1, toon:belly 16.1, toon:dark 29.6; best fit weathered
- per kind: front-store-boards 12.7, front-store-card 12.2, front-hardware-boards 28.8, front-hardware-card 1.6, shop-store-boards 5.6, shop-store-card 1.6, teacup 40.4, teapot 11.3, cup-rack 15.5
