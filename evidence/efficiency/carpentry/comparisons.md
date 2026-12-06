# The carpentry studio, measured

From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views.

## One workbench, five ways

The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| TRELLIS, as made | 1,298 | 260.0; 4.992; 70%; 0.141; 9 | 578.8; 2.243; 68%; 0.305; 8 | 2334.2; 0.556; 66%; 1.179; 7 | 9348.0; 0.139; 64%; 4.605; 6 |
| TRELLIS, re-mapped to oak | 1,298 | 259.5; 5.002; 67%; 0.134; 13 | 580.0; 2.238; 66%; 0.295; 10 | 2353.0; 0.552; 64%; 1.165; 10 | 9400.8; 0.138; 63%; 4.562; 10 |
| Kit, flat blocks | 192 | 301.0; 0.638; 73%; 1.138; 10 | 690.8; 0.278; 70%; 2.519; 10 | 2771.0; 0.069; 68%; 9.756; 7 | 10945.5; 0.018; 67%; 38.317; 8 |
| Kit, pixel grain | 192 | 341.0; 0.563; 74%; 1.311; 8 | 775.5; 0.248; 64%; 2.607; 8 | 3110.2; 0.062; 62%; 9.962; 7 | 12402.5; 0.015; 61%; 39.138; 7 |
| Kit, textured | 192 | 341.0; 0.563; 76%; 1.346; 9 | 770.0; 0.249; 73%; 2.919; 11 | 3078.8; 0.062; 69%; 11.084; 8 | 12221.2; 0.016; 69%; 43.81; 8 |

## Lattice three ways

Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 383.8; 2.981; 90%; 0.304; 12 | 862.2; 1.327; 90%; 0.679; 11 | 3464.5; 0.33; 89%; 2.709; 11 | 13840.2; 0.083; 89%; 10.788; 11 |
| Arbor, thin boxes | 652 | 531.0; 1.228; 86%; 0.701; 7 | 1192.8; 0.547; 85%; 1.553; 9 | 4744.5; 0.137; 82%; 5.943; 12 | 18581.8; 0.035; 79%; 22.505; 11 |
| Arbor, pixel card | 272 | 526.9; 0.516; 90%; 1.736; 6 | 1164.5; 0.234; 88%; 3.79; 10 | 4247.1; 0.064; 84%; 13.078; 12 | 17161.2; 0.016; 82%; 51.864; 13 |
| Arbor, decal | 276 | 647.5; 0.426; 88%; 2.052; 11 | 1443.0; 0.191; 86%; 4.491; 14 | 5810.5; 0.048; 85%; 17.941; 12 | 23014.8; 0.012; 83%; 69.289; 10 |
| Trellis panel, pixel card | 50 | 252.0; 0.198; 80%; 4.012; 6 | 478.8; 0.104; 84%; 8.079; 7 | 1558.8; 0.032; 86%; 26.681; 8 | 6239.5; 0.008; 83%; 103.944; 8 |
| Rope net, thin boxes | 312 | 278.8; 1.119; 86%; 0.77; 10 | 612.2; 0.51; 83%; 1.631; 8 | 2492.0; 0.125; 85%; 6.798; 8 | 9963.8; 0.031; 83%; 26.65; 12 |
| Rope net, pixel card | 26 | 379.8; 0.068; 89%; 13.058; 6 | 685.8; 0.038; 89%; 23.419; 9 | 2027.2; 0.013; 83%; 64.725; 13 | 7977.0; 0.003; 82%; 250.301; 11 |
| Rope net, decal | 28 | 624.2; 0.045; 88%; 19.723; 5 | 1397.0; 0.02; 68%; 33.665; 6 | 5596.2; 0.005; 39%; 77.949; 6 | 22384.8; 0.001; 39%; 311.403; 6 |

## Turned and hybrid

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Barrel, lathe | 176 | 124.3; 1.416; 66%; 0.467; 13 | 279.1; 0.631; 66%; 1.047; 15 | 1117.0; 0.158; 62%; 3.923; 15 | 4465.7; 0.039; 57%; 14.593; 15 |
| Capstan, lathe | 200 | 186.0; 1.075; 89%; 0.828; 12 | 405.4; 0.493; 90%; 1.816; 12 | 1647.9; 0.121; 88%; 7.273; 14 | 6552.3; 0.031; 91%; 29.79; 13 |
| Spindle, lathe | 68 | 13.8; 4.945; 36%; 0.074; 5 | 31.0; 2.194; 19%; 0.086; 4 | 119.0; 0.571; 54%; 0.943; 6 | 449.8; 0.151; 53%; 3.485; 6 |
| Table on turned legs | 252 | 159.5; 1.58; 56%; 0.357; 9 | 355.2; 0.709; 64%; 0.908; 8 | 1439.9; 0.175; 64%; 3.686; 6 | 5744.8; 0.044; 65%; 14.9; 9 |
| Table top for the TRELLIS legs, kit | 84 | 124.5; 0.675; 21%; 0.31; 5 | 284.5; 0.295; 26%; 0.867; 7 | 1117.0; 0.075; 23%; 3.012; 4 | 4472.0; 0.019; 20%; 10.768; 4 |
| Chair, kit | 120 | 55.9; 2.146; 70%; 0.324; 10 | 128.0; 0.938; 81%; 0.861; 10 | 508.2; 0.236; 72%; 3.038; 13 | 2031.1; 0.059; 68%; 11.539; 14 |
| Boat on stocks, kit | - | - | - | - | - |
| Lumber rack, kit | 432 | 634.2; 0.681; 73%; 1.075; 13 | 1429.0; 0.302; 76%; 2.516; 13 | 5688.5; 0.076; 77%; 10.176; 13 | 22911.2; 0.019; 77%; 40.995; 11 |
| Tool wall, kit | 212 | 129.2; 1.64; 46%; 0.282; 8 | 288.8; 0.734; 37%; 0.508; 7 | 1178.2; 0.18; 38%; 2.096; 4 | 4658.2; 0.046; 36%; 8.027; 4 |
| Lathe, kit | 180 | 197.2; 0.913; 82%; 0.902; 10 | 457.5; 0.393; 77%; 1.966; 12 | 1798.0; 0.1; 77%; 7.689; 12 | 7373.2; 0.024; 74%; 30.386; 10 |

## TRELLIS for form, against the kit

Each TRELLIS piece is form only: its own wood colours re-mapped by brightness onto the species named. The hybrid table is the kit top plus four instances of one TRELLIS leg.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Capstan, lathe | 200 | 186.0; 1.075; 89%; 0.828; 12 | 405.4; 0.493; 90%; 1.816; 12 | 1647.9; 0.121; 88%; 7.273; 14 | 6552.3; 0.031; 91%; 29.79; 13 |
| Capstan, TRELLIS (re-mapped to oak) | 428 | 134.2; 3.188; 78%; 0.246; 10 | 302.9; 1.413; 76%; 0.542; 10 | 1214.8; 0.352; 76%; 2.169; 7 | 4857.1; 0.088; 75%; 8.518; 7 |
| Barrel, lathe | 176 | 124.3; 1.416; 66%; 0.467; 13 | 279.1; 0.631; 66%; 1.047; 15 | 1117.0; 0.158; 62%; 3.923; 15 | 4465.7; 0.039; 57%; 14.593; 15 |
| Barrel, TRELLIS (re-mapped to oak): the control | 310 | 174.9; 1.773; 67%; 0.377; 12 | 387.0; 0.801; 68%; 0.851; 11 | 1555.9; 0.199; 68%; 3.397; 11 | 6217.2; 0.05; 67%; 13.408; 11 |
| Chair, kit | 120 | 55.9; 2.146; 70%; 0.324; 10 | 128.0; 0.938; 81%; 0.861; 10 | 508.2; 0.236; 72%; 3.038; 13 | 2031.1; 0.059; 68%; 11.539; 14 |
| Chair with a carved back, TRELLIS (walnut) | 576 | 124.2; 4.636; 56%; 0.12; 6 | 282.9; 2.036; 56%; 0.273; 5 | 1137.4; 0.506; 54%; 1.068; 5 | 4550.5; 0.127; 54%; 4.251; 5 |
| Arbor, pixel card (kit) | 272 | 526.9; 0.516; 90%; 1.736; 6 | 1164.5; 0.234; 88%; 3.79; 10 | 4247.1; 0.064; 84%; 13.078; 12 | 17161.2; 0.016; 82%; 51.864; 13 |
| Arbor with a scrolled top, TRELLIS (weathered) | 900 | 659.9; 1.364; 67%; 0.491; 11 | 1483.2; 0.607; 64%; 1.063; 10 | 5984.9; 0.15; 64%; 4.28; 11 | 23978.5; 0.038; 64%; 17.031; 11 |
| Ship's wheel, TRELLIS (oak): thin spokes | 898 | 105.5; 8.512; 67%; 0.078; 14 | 239.2; 3.753; 68%; 0.181; 13 | 951.5; 0.944; 64%; 0.684; 14 | 3813.0; 0.236; 63%; 2.675; 14 |
| Figurehead, TRELLIS (cream paint) | 806 | 140.6; 5.732; 78%; 0.137; 11 | 315.9; 2.552; 76%; 0.296; 11 | 1271.2; 0.634; 69%; 1.091; 9 | 5064.2; 0.159; 69%; 4.334; 10 |
| Cabriole leg, TRELLIS (walnut), one of four | 300 | 18.9; 15.831; 70%; 0.044; 9 | 41.5; 7.22; 74%; 0.102; 8 | 168.8; 1.777; 68%; 0.381; 10 | 674.6; 0.445; 67%; 1.498; 9 |
| Table top for the legs, kit | 84 | 124.5; 0.675; 21%; 0.31; 5 | 284.5; 0.295; 26%; 0.867; 7 | 1117.0; 0.075; 23%; 3.012; 4 | 4472.0; 0.019; 20%; 10.768; 4 |
| Table on turned legs, kit | 252 | 159.5; 1.58; 56%; 0.357; 9 | 355.2; 0.709; 64%; 0.908; 8 | 1439.9; 0.175; 64%; 3.686; 6 | 5744.8; 0.044; 65%; 14.9; 9 |

# Round three: the boat

Each cell: pixels one piece covers; triangles per pixel (a line has none: its segments are in the triangles column); the share a 12-triangle box gets wrong. A near part is drawn from Room in, a far part at Board and Plan. Mean of the four views.

| Part | triangles | Board (8) | Plan (16) | Room (24) | Close (48) | Detail (64) | Macro (96) |
|---|---|---|---|---|---|---|---|
| Hull (strakes, keel and stem, transom) | 506 | 283 px; 1.79; 98% | 1133 px; 0.447; 98% | 2530 px; 0.2; 98% | 10136 px; 0.05; 99% | 17997 px; 0.028; 99% | 40515 px; 0.012; 99% |
| Frames (ribs, inwales, beams) | 744 | 141 px; 5.286; 97% | 568 px; 1.309; 97% | 1274 px; 0.584; 97% | 5153 px; 0.144; 94% | 9114 px; 0.082; 92% | 20510 px; 0.036; 91% |
| Deck (planks, hatch, toerail) | 240 | 135 px; 1.781; 70% | 566 px; 0.424; 69% | 1233 px; 0.195; 69% | 4973 px; 0.048; 69% | 8853 px; 0.027; 69% | 19910 px; 0.012; 69% |
| Mast, boom, bowsprit: near | 144 | - | - | 832 px; 0.173; 98% | 3312 px; 0.043; 97% | 6135 px; 0.023; 97% | 14022 px; 0.01; 97% |
| Mast, boom, bowsprit: far (5 sides, its outline) | 82 | 60 px; 1.367; 97% | 299 px; 0.274; 96% | - | - | - | - |
| Shrouds and ratlines (a card a side) | 4 | 114 px; 0.035; 96% | 240 px; 0.017; 98% | 356 px; 0.011; 98% | 886 px; 0.005; 98% | 1565 px; 0.003; 98% | 3555 px; 0.001; 98% |
| Stays and halyards (lines) | 6 line segments | 209 px; 0.0; 96% | 417 px; 0.0; 98% | 666 px; 0.0; 98% | 1252 px; 0.0; 99% | 1718 px; 0.0; 99% | 2588 px; 0.0; 99% |
| Figurehead: mesh, near | 806 | - | - | 271 px; 2.977; 71% | 1092 px; 0.738; 66% | 1936 px; 0.416; 64% | 4356 px; 0.185; 62% |
| Figurehead: card baked at far sizes, far | 2 | 31 px; 0.065; 82% | 123 px; 0.016; 76% | - | - | - | - |
| Ship's wheel: mesh, near | 898 | - | - | 180 px; 4.996; 77% | 716 px; 1.254; 75% | 1279 px; 0.702; 74% | 2886 px; 0.311; 74% |
| Ship's wheel: card, far | 2 | 20 px; 0.101; 81% | 80 px; 0.025; 78% | - | - | - | - |
| Capstan: lofted, near | 200 | - | - | 248 px; 0.806; 78% | 998 px; 0.2; 75% | 1775 px; 0.113; 74% | 3993 px; 0.05; 73% |
| Capstan: far (5 sides) | 72 | 26 px; 2.769; 91% | 108 px; 0.668; 84% | - | - | - | - |
| Barrel (lofted, 4 hoops by colour): near | 196 | - | - | 279 px; 0.703; 74% | 1154 px; 0.17; 72% | 2033 px; 0.096; 71% | 4577 px; 0.043; 71% |
| Barrel: far (5 sides) | 68 | 24 px; 2.79; 92% | 104 px; 0.652; 84% | - | - | - | - |
| Cradle and shores | 108 | 66 px; 1.643; 50% | 270 px; 0.399; 48% | 614 px; 0.176; 45% | 2420 px; 0.045; 43% | 4325 px; 0.025; 42% | 9742 px; 0.011; 41% |
| Staging | 168 | 261 px; 0.644; 96% | 1053 px; 0.16; 94% | 2322 px; 0.072; 95% | 9578 px; 0.018; 93% | 16684 px; 0.01; 92% | 37971 px; 0.004; 91% |
| Steam box | 136 | 130 px; 1.048; 71% | 524 px; 0.26; 67% | 1193 px; 0.114; 65% | 4775 px; 0.028; 62% | 8526 px; 0.016; 62% | 19072 px; 0.007; 61% |
| Lumber stack | 216 | 118 px; 1.834; 44% | 474 px; 0.456; 47% | 1079 px; 0.2; 51% | 4344 px; 0.05; 50% | 7723 px; 0.028; 50% | 17498 px; 0.012; 51% |
| Rigging test: thin boxes | 140 | 60 px; 2.333; 95% | 259 px; 0.541; 96% | 552 px; 0.254; 94% | 2199 px; 0.064; 95% | 3946 px; 0.035; 95% | 8831 px; 0.016; 94% |
| Rigging test: card (and its mast) | 34 | 60 px; 0.562; 86% | 250 px; 0.136; 90% | 504 px; 0.067; 92% | 1976 px; 0.017; 90% | 3523 px; 0.01; 90% | 7928 px; 0.004; 92% |
| Rigging test: card's stay (lines) | 1 line segments | 18 px; 0.0; 93% | 36 px; 0.0; 97% | 56 px; 0.0; 98% | 112 px; 0.0; 99% | 148 px; 0.0; 99% | 222 px; 0.0; 99% |
| Rigging test: mast of the lines one | 32 | 39 px; 0.826; 92% | 181 px; 0.177; 93% | 426 px; 0.075; 93% | 1784 px; 0.018; 94% | 3240 px; 0.01; 95% | 7318 px; 0.004; 95% |
| Rigging test: lines | 9 line segments | 55 px; 0.0; 90% | 120 px; 0.0; 94% | 184 px; 0.0; 96% | 383 px; 0.0; 98% | 511 px; 0.0; 98% | 774 px; 0.0; 99% |

| Swap (near against far) | Board | Plan | Room | Close |
|---|---|---|---|---|
| Mast | 18% (16%) | 32% (12%) | 30% (12%) | 38% (10%) |
| Figurehead: mesh against far card | 43% (19%) | 25% (8%) | 29% (11%) | 24% (8%) |
| Ship's wheel: mesh against far card | 39% (15%) | 41% (16%) | 44% (14%) | 39% (11%) |
| Capstan | 27% (10%) | 27% (7%) | 27% (7%) | 26% (7%) |
| Barrel | 51% (18%) | 54% (20%) | 55% (18%) | 51% (20%) |

**Crawl**: the camera moved one game pixel; the share of a piece's pixels that change beyond moving with it.

| Piece | Board: dither held by the piece (now) / by the screen (before) | Plan: dither held by the piece (now) / by the screen (before) |
|---|---|---|
| boat-shrouds | 0% / 100% | 0% / 0% |
| boat-stays | 0% / 0% | 0% / 0% |
| rig-test-boxes | 0% / 0% | 0% / 0% |
| rig-test-cards | 0% / 56% | 0% / 0% |
| kit-net-card | 0% / 70% | 0% / 83% |
| kit-arbor-card | 0% / 39% | 0% / 55% |

**Cards at dusk** (lamps lit, 0.85 of the way to night): a card against its mesh, the share of pixels that differ, day / dusk.

| Pair | Plan | Room | Close |
|---|---|---|---|
| Paint shop: wheel, four views | 34% / 12% | 37% / 13% | 24% / 9% |
| Paint shop: figurehead | 18% / 35% | 9% / 33% | 10% / 36% |
| Boat: figurehead, far card | 25% / 14% | 29% / 17% | 24% / 14% |
| Boat: wheel, far card | 41% / 33% | 44% / 35% | 39% / 33% |

**The project** (the boat, its fittings, staging, steam box, lumber, lamps and the rig tests: 33 pieces):

| Zoom | triangles drawn | pixels | tri/px | of the level's drawn triangles |
|---|---|---|---|---|
| Board (8) | 4,362 | 2,004 | 2.177 | 4,362 of 33,326 |
| Plan (16) | 4,362 | 7,569 | 0.576 | 4,362 of 33,326 |
| Room (24) | 6,508 | 16,692 | 0.39 | 6,508 of 36,996 |
| Close (48) | 6,508 | 65,260 | 0.1 | 6,508 of 36,996 |
| Detail (64) | 6,508 | 115,567 | 0.056 | 6,508 of 36,996 |
| Macro (96) | 6,508 | 259,448 | 0.025 | 6,508 of 36,996 |

| The level | page triangles | memory | draws | Plan tri/px | triangles drawn at Plan |
|---|---|---|---|---|---|
| round two (the halls) | 44,615 | 11.8 MB | 11 | 1.619 | 30,916 |
| round three (and the boat) | 50,609 | 12.4 MB | 12 | 1.28 | 33,326 |

# Round two: the halls

Each cell: pixels one piece covers; triangles per pixel; the share a 12-triangle box gets wrong; bytes held per pixel. Pairs: the share of the two builds' pixels that differ visibly (dE 15), the silhouette part in brackets. Mean of the four views.

## The joinery hall: swap by zoom

The far half is drawn at Board and Plan, the near half from Room in (the swap at 24 px a metre). The pop is the near-against-far difference at the zoom the swap happens.

| Piece | triangles | Board (8) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Turned table, always full | 252 | 37 px; 6.765; 62%; 731 B | 160 px; 1.58; 56%; 171 B | 355 px; 0.709; 64%; 77 B | 1440 px; 0.175; 64%; 19 B |
| Turned table, far half (posts) | 108 | 45 px; 2.413; 56%; 261 B | 185 px; 0.585; 49%; 63 B | - | - |
| Turned table, near half | 252 | - | - | 349 px; 0.722; 62%; 78 B | 1427 px; 0.177; 60%; 19 B |
| Barrel, always full | 176 | 31 px; 5.73; 64%; 673 B | 124 px; 1.416; 66%; 166 B | 279 px; 0.631; 66%; 74 B | 1117 px; 0.158; 62%; 18 B |
| Barrel, far half (a post) | 60 | 53 px; 1.137; 7%; 123 B | 210 px; 0.286; 10%; 31 B | - | - |
| Barrel, near half | 176 | - | - | 293 px; 0.6; 62%; 65 B | 1178 px; 0.149; 56%; 16 B |
| Figurehead, always full | 806 | 36 px; 22.311; 83%; 1585 B | 141 px; 5.732; 78%; 407 B | 316 px; 2.552; 76%; 181 B | 1271 px; 0.634; 69%; 45 B |
| Figurehead, far half (TRELLIS at 200) | 200 | 32 px; 6.154; 88%; 806 B | 130 px; 1.544; 81%; 202 B | - | - |
| Figurehead, near half | 806 | - | - | 306 px; 2.634; 79%; 298 B | 1220 px; 0.661; 76%; 75 B |
| Ship's wheel, always full | 898 | 27 px; 33.57; 80%; 4097 B | 106 px; 8.512; 67%; 1039 B | 239 px; 3.753; 68%; 458 B | 952 px; 0.944; 64%; 115 B |
| Ship's wheel, far half (TRELLIS at 240, lumps) | 240 | 23 px; 10.435; 78%; 1390 B | 96 px; 2.494; 68%; 332 B | - | - |
| Ship's wheel, near half | 898 | - | - | 219 px; 4.1; 67%; 500 B | 887 px; 1.012; 64%; 124 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Turned table: near against far (the pop) | 34% (17%) | 32% (15%) | 42% (17%) | 42% (16%) |
| Barrel: near against far | 56% (27%) | 60% (29%) | 54% (26%) | 49% (24%) |
| Figurehead: near against far | 18% (5%) | 21% (5%) | 21% (6%) | 22% (6%) |
| Ship's wheel: near against far | 19% (3%) | 31% (6%) | 30% (6%) | 33% (6%) |

## The paint shop: flat cards from 3D pieces

A card is one quad (2 triangles) and its sheet: every size the toons use (48, 32, 24, 16, 12, 8 px a metre), each corner; lit by the room from its baked facing, as the toons are.

| Piece | triangles | Board (8) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Ship's wheel, mesh | 898 | 26 px; 34.21; 79%; 4175 B | 106 px; 8.472; 80%; 1034 B | 240 px; 3.738; 79%; 456 B | 952 px; 0.944; 79%; 115 B |
| Ship's wheel, card, four views | 2 | 25 px; 0.08; 77%; 6312 B | 106 px; 0.019; 81%; 1489 B | 232 px; 0.009; 81%; 679 B | 930 px; 0.002; 79%; 170 B |
| Ship's wheel, card, two views and mirrors | 2 | 20 px; 0.099; 79%; 3939 B | 82 px; 0.024; 82%; 970 B | 182 px; 0.011; 82%; 440 B | 731 px; 0.003; 80%; 109 B |
| Figurehead, mesh | 806 | 35 px; 23.029; 84%; 2602 B | 140 px; 5.757; 78%; 650 B | 317 px; 2.541; 74%; 287 B | 1266 px; 0.637; 72%; 72 B |
| Figurehead, card, four views | 2 | 36 px; 0.056; 80%; 6087 B | 144 px; 0.014; 73%; 1514 B | 320 px; 0.006; 73%; 681 B | 1274 px; 0.002; 70%; 171 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Ship's wheel: mesh against card | 53% (23%) | 34% (9%) | 37% (11%) | 24% (8%) |
| Ship's wheel: mesh against the two-view card | 52% (23%) | 36% (9%) | 37% (10%) | 26% (7%) |
| Figurehead: mesh against card | 38% (17%) | 18% (6%) | 9% (2%) | 10% (3%) |

## The mould loft: TRELLIS for the shape, a recipe for the build

The lofted recipe is made by carpentry/loft.py from the cleaned TRELLIS mesh with no hand tuning: rings by height, bars where the shape stands out, iron where it is painted dark.

| Piece | triangles | Board (8) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Barrel, TRELLIS | 310 | 43 px; 7.209; 70%; 991 B | 175 px; 1.773; 67%; 244 B | 387 px; 0.801; 68%; 110 B | 1556 px; 0.199; 68%; 27 B |
| Barrel, lofted from it | 196 | 36 px; 5.407; 83%; 584 B | 153 px; 1.281; 74%; 138 B | 336 px; 0.582; 73%; 63 B | 1361 px; 0.144; 70%; 16 B |
| Barrel, hand recipe | 176 | 31 px; 5.73; 64%; 673 B | 124 px; 1.416; 66%; 166 B | 279 px; 0.631; 66%; 74 B | 1117 px; 0.158; 62%; 18 B |
| Capstan, TRELLIS | 428 | 34 px; 12.681; 80%; 1428 B | 134 px; 3.188; 78%; 359 B | 303 px; 1.413; 76%; 159 B | 1215 px; 0.352; 76%; 40 B |
| Capstan, lofted from it | 200 | 32 px; 6.349; 80%; 686 B | 128 px; 1.562; 76%; 169 B | 288 px; 0.696; 75%; 75 B | 1147 px; 0.174; 72%; 19 B |
| Capstan, hand recipe | 200 | 45 px; 4.42; 91%; 523 B | 186 px; 1.075; 89%; 128 B | 405 px; 0.493; 90%; 58 B | 1648 px; 0.121; 88%; 14 B |
| Cabriole leg, TRELLIS | 300 | 4 px; 68.182; 57%; 3681 B | 19 px; 15.831; 70%; 855 B | 42 px; 7.22; 74%; 390 B | 169 px; 1.777; 68%; 96 B |
| Cabriole leg, lofted from it | 116 | 4 px; 25.778; 51%; 2784 B | 19 px; 6.187; 73%; 668 B | 41 px; 2.847; 67%; 307 B | 173 px; 0.671; 66%; 72 B |
| Turned leg, hand recipe | 56 | 2 px; 28.0; 47%; 3024 B | 8 px; 7.0; 50%; 756 B | 21 px; 2.635; 55%; 285 B | 89 px; 0.631; 54%; 68 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Barrel: TRELLIS against lofted | 59% (23%) | 58% (16%) | 61% (16%) | 59% (14%) |
| Barrel: TRELLIS against hand | 55% (22%) | 59% (21%) | 63% (19%) | 66% (19%) |
| Capstan: TRELLIS against lofted | 46% (21%) | 47% (16%) | 46% (14%) | 47% (14%) |
| Capstan: TRELLIS against hand | 59% (46%) | 69% (48%) | 67% (46%) | 69% (48%) |
| Leg: TRELLIS against lofted | 5% (5%) | 42% (22%) | 37% (18%) | 43% (18%) |
| Leg: TRELLIS against the hand-turned leg | 62% (57%) | 78% (71%) | 76% (65%) | 77% (64%) |

## The carving shed: recipe furniture, a TRELLIS ornament

A hybrid is two kinds: its recipe part and its TRELLIS ornament (the arbor has two tops).

| Piece | triangles | Board (8) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Chair, recipe | 120 | 16 px; 7.539; 72%; 814 B | 56 px; 2.146; 70%; 232 B | 128 px; 0.938; 81%; 101 B | 508 px; 0.236; 72%; 26 B |
| Chair, TRELLIS carved | 576 | 31 px; 18.581; 57%; 1776 B | 124 px; 4.636; 56%; 443 B | 283 px; 2.036; 56%; 195 B | 1137 px; 0.506; 54%; 48 B |
| Chair, recipe seat (the hybrid) | 84 | 5 px; 17.684; 76%; 1910 B | 34 px; 2.471; 62%; 267 B | 74 px; 1.139; 61%; 123 B | 312 px; 0.269; 55%; 29 B |
| Chair, TRELLIS back cut off (the hybrid) | 288 | 8 px; 33.882; 35%; 9283 B | 33 px; 8.794; 47%; 2409 B | 76 px; 3.802; 46%; 1042 B | 308 px; 0.935; 40%; 256 B |
| Arbor, recipe with pixel cards | 272 | 165 px; 1.645; 81%; 178 B | 527 px; 0.516; 90%; 56 B | 1164 px; 0.234; 88%; 25 B | 4247 px; 0.064; 84%; 7 B |
| Arbor, TRELLIS scrolled | 900 | 160 px; 5.625; 67%; 383 B | 660 px; 1.364; 67%; 93 B | 1483 px; 0.607; 64%; 41 B | 5985 px; 0.15; 64%; 10 B |
| Arbor, recipe posts (the hybrid) | 76 | 141 px; 0.54; 70%; 58 B | 432 px; 0.176; 81%; 19 B | 870 px; 0.087; 80%; 9 B | 3178 px; 0.024; 80%; 3 B |
| Arbor, TRELLIS top cut off, one of two (the hybrid) | 262 | 45 px; 5.79; 57%; 931 B | 182 px; 1.438; 54%; 231 B | 409 px; 0.64; 53%; 103 B | 1635 px; 0.16; 51%; 26 B |

## The level, round one against round two (the halls added)

| | piece triangles | drawn at Plan | Plan tri/px | Room tri/px | page triangles | memory | draws |
|---|---|---|---|---|---|---|---|
| round one (boathouse and yard) | 21,704 | 21,704 | 1.556 | 0.699 | 26,567 | 10.4 MB | 8 |
| round two (and the four halls) | 37,898 | 33,326 | 1.28 | 0.644 | 50,609 | 12.4 MB | 12 |

## Old against new: the seven TRELLIS pieces, greybox then mesh

Greyboxes (tiers in the piece's profile, the proxy colour) from `evidence/efficiency/carpentry-greybox/`; meshes now. Plan and Room.

| Piece | greybox triangles | mesh triangles | Plan px: greybox, mesh | Plan tri/px: greybox, mesh | Plan earned: greybox, mesh | Room earned px/tri: greybox, mesh | colours at Room: greybox, mesh |
|---|---|---|---|---|---|---|---|
| carp-figurehead | 58 | 806 | 169.8, 140.6 | 0.342, 5.732 | 53%, 78% | 3.263, 0.296 | 9, 11 |
| carp-cabriole-leg | 58 | 300 | 17.6, 18.9 | 3.302, 15.831 | 16%, 70% | 0.245, 0.102 | 8, 8 |
| carp-chair-carved | 34 | 576 | 185.0, 124.2 | 0.184, 4.636 | 5%, 56% | 0.923, 0.273 | 8, 5 |
| carp-capstan | 58 | 428 | 294.5, 134.2 | 0.197, 3.188 | 54%, 78% | 5.92, 0.542 | 8, 10 |
| carp-ships-wheel | 34 | 898 | 210.0, 105.5 | 0.162, 8.512 | 31%, 67% | 4.086, 0.181 | 7, 13 |
| carp-arbor-scroll | 46 | 900 | 909.5, 659.9 | 0.051, 1.364 | 19%, 67% | 10.114, 1.063 | 5, 10 |
| carp-barrel | 34 | 310 | 184.8, 174.9 | 0.184, 1.773 | 34%, 67% | 3.414, 0.851 | 9, 11 |

| Level | piece triangles | Plan tri/px | Plan tri per earned px | Room tri/px | bytes/px at Plan | page memory |
|---|---|---|---|---|---|---|
| with greyboxes | 16,276 | 1.133 | 1.751 | 0.509 | 111.0 | 7.5 MB |
| with the meshes | 37,898 | 1.28 | 1.704 | 0.644 | 166.8 | 12.4 MB |

## Benches

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Log bench, TRELLIS as made | 484 | 91.2; 5.304; 57%; 0.107; 8 | 205.8; 2.352; 54%; 0.23; 10 | 816.0; 0.593; 56%; 0.943; 10 | 3271.8; 0.148; 54%; 3.665; 7 |
| Log bench, TRELLIS re-mapped to oak | 484 | 131.2; 3.688; 58%; 0.159; 10 | 296.2; 1.634; 59%; 0.361; 9 | 1187.0; 0.408; 59%; 1.45; 6 | 4734.8; 0.102; 59%; 5.769; 6 |
| Bench, kit | 60 | 104.8; 0.573; 55%; 0.952; 7 | 240.1; 0.25; 52%; 2.084; 10 | 955.1; 0.063; 49%; 7.756; 9 | 3738.6; 0.016; 49%; 30.629; 6 |

## The looks: the whole level in each

The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, as the toons are), four views, at that zoom only, 2 triangles a piece.

| Look | held for the wood's look | Plan: tri per earned px, oak to its ramp | Room: tri per earned px, oak to its ramp | Close: tri per earned px, oak to its ramp | Macro: tri per earned px, oak to its ramp |
|---|---|---|---|---|---|
| textured | a 64-texel grain tile per species: 0.15 MB | 2.169; dE 2.3 | 0.987; dE 2.3 | 0.261; dE 2.3 | 0.067; dE 2.3 |
| flat | nothing | 2.161; dE 1.8 | 0.985; dE 1.8 | 0.259; dE 1.8 | 0.066; dE 1.8 |
| grain | nothing (a few uniforms) | 2.161; dE 2.3 | 0.987; dE 2.3 | 0.259; dE 2.3 | 0.065; dE 2.3 |
| sprites (estimated) | one sheet per zoom | 2.81 MB for every kind, 2 triangles a piece | 5.63 MB for every kind, 2 triangles a piece | 19.93 MB for every kind, 2 triangles a piece | 74.79 MB for every kind, 2 triangles a piece |

## Coherence by species (at macro)

| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |
|---|---|---|---|
| oak | 29 | 1.8 | 4.7 (13.2) |
| pine | 9 | 1.6 | 6.5 (23.0) |
| walnut | 12 | 3.1 | 7.2 (35.8) |
| weathered | 14 | 2.8 | 4.2 (17.2) |
| painted | 1 | 3.3 | 0.0 (0.0) |
| painted:cream | 5 | 2.1 | 0.0 (0.0) |
| hemp | 5 | (best fit pine: 4.8) | 7.2 (14.4) |
| all | 74 | (best fit oak: 4.9) | 11.8 (26.6) |
| santa (baseline, all wood) | 14 | best fit pine: 11.2 | 11.5 (43.1) |
| pottery (baseline, all wood) | 3 | best fit oak: 10.0 | 4.4 (7.5) |

## The level beside the baselines

| Level | piece triangles | Board tri/px | Plan tri/px | Room tri/px | Close tri/px | Macro tri/px |
|---|---|---|---|---|---|---|
| carpentry | 37,898 | 4.918 | 1.28 | 0.644 | 0.163 | 0.041 |
| santa | 65,106 | 11.297 | 2.827 | 1.257 | 0.314 | 0.079 |
| pottery | 82,043 | 7.986 | 4.49 | 1.993 | 1.122 | 0.125 |

# Round four: the street

From `evidence/efficiency/street-walks-pieces/`, `street-pieces/`, `street-views/v0..3/`, `street-planks/` and `street/` (`just street 8075`). Board is 8 px/m throughout (`--board 8`), as the street rests at on a phone. Cells: pixels one piece covers, triangles per pixel.

## 1. Plank scaling: the boardwalk at four lengths, four ways

Every deck stands on the same stumps (every 2 m) and bearers; only the deck changes. `boards`: a board a plank (0.15 m, 12 mm gaps); `seams`: one deck board planked in paint; `naive`: one board, every seam painted at its true 12 mm; `flat`: one plain board.

| Deck | length | triangles | Board (8): px, tri/px | Plan (16): px, tri/px | Room (24): px, tri/px |
|---|---|---|---|---|---|
| boards | 5 m | 516 | 509.5, 1.013 | 2,022.5, 0.255 | 4,573.0, 0.113 |
| boards | 10 m | 996 | 971.0, 1.026 | 3,908.0, 0.255 | 8,776.0, 0.113 |
| boards | 20 m | 1,908 | 1,906.5, 1.001 | 7,644.5, 0.25 | 17,194.0, 0.111 |
| boards | 40 m | 3,756 | 3,671.5, 1.023 | 15,111.5, 0.249 | 33,706.5, 0.111 |
| seams | 5 m | 132 | 508.5, 0.26 | 2,031.5, 0.065 | 4,569.0, 0.029 |
| seams | 10 m | 204 | 973.5, 0.21 | 3,907.0, 0.052 | 8,774.5, 0.023 |
| seams | 20 m | 324 | 1,913.5, 0.169 | 7,646.0, 0.042 | 17,193.0, 0.019 |
| seams | 40 m | 564 | 3,784.0, 0.149 | 15,113.0, 0.037 | 34,023.5, 0.017 |
| naive | 5 m | 132 | 495.5, 0.266 | 2,033.5, 0.065 | 4,535.5, 0.029 |
| naive | 10 m | 204 | 947.0, 0.215 | 3,910.5, 0.052 | 8,704.0, 0.023 |
| naive | 20 m | 324 | 1,856.0, 0.175 | 7,647.0, 0.042 | 17,040.5, 0.019 |
| naive | 40 m | 564 | 3,729.0, 0.151 | 15,115.0, 0.037 | 34,028.5, 0.017 |
| flat | 5 m | 132 | 510.0, 0.259 | 2,031.0, 0.065 | 4,576.5, 0.029 |
| flat | 10 m | 204 | 975.0, 0.209 | 3,901.0, 0.052 | 8,780.5, 0.023 |
| flat | 20 m | 324 | 1,911.0, 0.17 | 7,639.0, 0.042 | 17,195.5, 0.019 |
| flat | 40 m | 564 | 3,783.5, 0.149 | 15,111.5, 0.037 | 33,713.0, 0.017 |
| boards, planks 0.3 m | 20 m | 1,116 | 1,911.5, 0.584 | 7,639.0, 0.146 | 17,189.0, 0.065 |

## 2. Moire and shimmer on long plank runs

From `carpentry/street_measure.py`. Seams are one every 0.15 m. `shown`: the share of them that show on a row; `cv`: how uneven the gaps between them are; `crawl`: the camera moved one game pixel.

| Deck | 8 px/m: shown, cv, crawl | 12 px/m: shown, cv, crawl | 16 px/m: shown, cv, crawl | 24 px/m: shown, cv, crawl | 32 px/m: shown, cv, crawl | 48 px/m: shown, cv, crawl |
|---|---|---|---|---|---|---|
| bw-boards-20 | 0.04, 0.00, 0.000 | 0.13, 0.00, 0.000 | 0.10, 0.00, 0.000 | 0.49, 0.71, 0.000 | 0.64, 0.72, 0.000 | 0.87, 0.71, 0.000 |
| bw-naive-20 | 0.14, 0.00, 0.000 | 0.21, 0.00, 0.000 | 0.31, 0.43, 0.000 | 0.36, 1.04, 0.000 | 0.56, 0.59, 0.000 | 0.89, 0.34, 0.000 |
| bw-seams-20 | 0.27, 0.07, 0.000 | 0.36, 0.08, 0.000 | 0.54, 0.07, 0.000 | 0.56, 0.14, 0.000 | 1.06, 0.07, 0.000 | 1.05, 0.05, 0.000 |
| bw-flat-20 | 0.00, 0.00, 0.000 | 0.00, 0.00, 0.000 | 0.00, 0.00, 0.000 | 0.00, 0.00, 0.000 | 0.00, 0.00, 0.000 | 0.00, 0.00, 0.000 |

The zoom gliding from 16 to 24 px/m in half pixels: how far `shown` jumps from step to step (the shimmer while it moves), and the mean cv.

| Deck | mean jump | largest jump | shown, least to most | mean cv |
|---|---|---|---|---|
| bw-boards-20 | 0.119 | 0.482 | 0.01 to 0.49 | 0.44 |
| bw-naive-20 | 0.123 | 0.559 | 0.31 to 0.92 | 0.43 |
| bw-seams-20 | 0.010 | 0.041 | 0.53 to 0.57 | 0.07 |
| bw-flat-20 | 0.000 | 0.000 | 0.00 to 0.00 | 0.00 |

## 3. False fronts: boards against one painted card, by view

The share of pixels that differ (dE 15), the silhouette part in brackets, from each corner. 0 and 1 are the south corners (the front seen); 2 and 3 the north (its back).

| Pair | view 0: Plan, Room, Close | view 1: Plan, Room, Close | view 2: Plan, Room, Close | view 3: Plan, Room, Close |
|---|---|---|---|---|
| front-store-boards against front-store-card | 39% (4%), 39% (3%), 37% (4%) | 37% (4%), 38% (4%), 36% (3%) | 73% (6%), 72% (4%), 74% (6%) | 73% (6%), 73% (5%), 74% (5%) |
| front-hardware-boards against front-hardware-card | 39% (2%), 40% (6%), 40% (4%) | 42% (4%), 41% (5%), 41% (5%) | 95% (7%), 98% (6%), 98% (5%) | 96% (6%), 96% (4%), 97% (5%) |
| shop-store-boards against shop-store-card | 26% (2%), 27% (2%), 28% (2%) | 28% (2%), 26% (1%), 26% (2%) | 9% (2%), 12% (3%), 12% (2%) | 9% (2%), 10% (2%), 11% (3%) |
| cups-tray against cups-tray-far | 64% (22%), 52% (9%), 51% (7%) | 60% (25%), 53% (7%), 50% (11%) | 60% (27%), 54% (10%), 48% (11%) | 68% (25%), 47% (9%), 48% (8%) |
| cups-tray against cups-tray-plain | 87% (11%), 82% (22%), 71% (3%) | 79% (10%), 76% (15%), 73% (2%) | 84% (12%), 81% (16%), 77% (2%) | 83% (15%), 76% (15%), 68% (2%) |
| cups-tray against cups-tray-card | 67% (2%), 64% (10%), 59% (10%) | 46% (8%), 46% (9%), 48% (10%) | 64% (14%), 58% (7%), 58% (9%) | 75% (10%), 64% (10%), 66% (14%) |

## 3 and 4. The pieces, one each

| Piece | triangles | Board (8): px, tri/px | Plan (16): px, tri/px | Room (24): px, tri/px | Close (48): px, tri/px | Macro (96): px, tri/px |
|---|---|---|---|---|---|---|
| front-store-boards | 614 | 1,175.2, 0.522 | 4,648.8, 0.132 | 10,415.0, 0.059 | 41,309.0, 0.015 | 164,451.5, 0.004 |
| front-store-card | 2 | 1,121.5, 0.002 | 4,414.0, 0.0 | 10,057.5, 0.0 | 40,069.0, 0.0 | 160,611.2, 0.0 |
| front-hardware-boards | 590 | 1,355.2, 0.435 | 5,382.0, 0.11 | 12,112.2, 0.049 | 48,466.8, 0.012 | 194,321.2, 0.003 |
| front-hardware-card | 2 | 1,368.5, 0.001 | 5,457.0, 0.0 | 12,230.8, 0.0 | 49,190.0, 0.0 | 196,093.8, 0.0 |
| shop-store-boards | 734 | 2,797.8, 0.262 | 11,109.0, 0.066 | 24,969.0, 0.029 | 99,759.8, 0.007 | 398,567.0, 0.002 |
| shop-store-card | 122 | 2,581.5, 0.047 | 10,294.8, 0.012 | 23,093.8, 0.005 | 92,393.5, 0.001 | 369,556.5, 0.0 |
| teacup | 60 | 0.2, 240.0 | 1.2, 48.0 | 3.0, 20.0 | 9.8, 6.154 | 45.8, 1.311 |
| teapot | 148 | 1.5, 98.667 | 7.0, 21.143 | 15.2, 9.705 | 61.5, 2.407 | 249.2, 0.594 |
| cups-tray | 732 | 6.2, 117.12 | 25.2, 28.99 | 54.0, 13.556 | 219.5, 3.335 | 871.5, 0.84 |
| cups-tray-plain | 492 | 5.8, 85.565 | 25.0, 19.68 | 52.8, 9.327 | 215.0, 2.288 | 864.8, 0.569 |
| cups-tray-far | 156 | 6.0, 26.0 | 25.5, 6.118 | 54.0, 2.889 | 217.2, 0.718 | 873.8, 0.179 |
| cups-tray-card | 2 | 4.5, 0.444 | 23.0, 0.087 | 49.5, 0.04 | 234.0, 0.009 | 936.0, 0.002 |
| cup-rack | 968 | 86.8, 11.159 | 337.8, 2.866 | 757.0, 1.279 | 3,025.2, 0.32 | 12,127.5, 0.08 |
| teapot-shelves | 1,848 | 99.0, 18.667 | 412.0, 4.485 | 900.2, 2.053 | 3,584.5, 0.516 | 14,380.8, 0.129 |

## 5. The whole street

| Zoom | triangles drawn | piece px | tri/px | world triangles |
|---|---|---|---|---|
| Board (8) | 11,096 | 18,246 | 0.608 | 6,320 |
| Plan (16) | 11,096 | 72,951 | 0.152 | 6,320 |
| Room (24) | 11,096 | 164,092 | 0.068 | 6,320 |
| Close (48) | 15,794 | 658,170 | 0.024 | 6,320 |
| Macro (96) | 15,794 | 2,631,159 | 0.006 | 6,320 |

The page on a phone: 22,532 triangles, 12.3 MB, 8 draws (budget 200,000, 70 MB, 40).

### Part by part (Plan and Room; a swapped cluster's near half is drawn from 32 px/m)

| Piece | count | triangles each | Board: px, tri/px | Plan: px, tri/px | Room: px, tri/px | Close: px, tri/px |
|---|---|---|---|---|---|---|
| teapot-shelves | 1 | 1,848 | 0.0, - | 0.0, - | 0.0, - | 4,619.5, 0.4 |
| cup-rack | 1 | 968 | 0.0, - | 0.0, - | 0.0, - | 5,162.5, 0.188 |
| walk-south | 1 | 840 | 3,414.0, 0.246 | 13,592.0, 0.062 | 30,719.5, 0.027 | 122,576.5, 0.007 |
| cups-tray | 1 | 732 | 0.0, - | 0.0, - | 0.0, - | 324.2, 2.258 |
| tree-fir | 1 | 699 | 229.2, 3.049 | 922.5, 0.758 | 2,068.2, 0.338 | 8,285.0, 0.084 |
| walk-north | 1 | 684 | 1,872.2, 0.365 | 7,477.8, 0.091 | 16,727.8, 0.041 | 66,928.5, 0.01 |
| tree-broadleaf | 1 | 638 | 580.0, 1.1 | 2,325.0, 0.274 | 5,228.5, 0.122 | 20,924.0, 0.03 |
| woodpile-summer | 1 | 598 | 30.2, 19.769 | 125.0, 4.784 | 278.5, 2.147 | 1,120.5, 0.534 |
| fern-clump | 1 | 596 | 7.2, 82.207 | 24.2, 24.577 | 63.2, 9.423 | 240.2, 2.481 |
| tree-birch | 1 | 592 | 262.8, 2.253 | 1,043.2, 0.567 | 2,352.0, 0.252 | 9,422.2, 0.063 |
| shrub-round | 1 | 499 | 28.8, 17.357 | 110.5, 4.516 | 253.0, 1.972 | 1,002.2, 0.498 |
| stool | 6 | 76 | 5.1, 14.829 | 17.3, 4.395 | 39.6, 1.92 | 153.7, 0.495 |
| box | 3 | 132 | 21.8, 6.046 | 87.8, 1.503 | 195.3, 0.676 | 780.9, 0.169 |
| table-set-1 | 1 | 388 | 0.0, - | 0.0, - | 0.0, - | 77.2, 5.023 |
| barrel | 2 | 176 | 20.4, 8.638 | 73.5, 2.395 | 168.9, 1.042 | 669.9, 0.263 |
| lamp-post | 4 | 84 | 33.9, 2.478 | 129.3, 0.65 | 293.0, 0.287 | 1,182.3, 0.071 |
| troll-set | 1 | 328 | 0.0, - | 0.0, - | 0.0, - | 125.5, 2.614 |
| counter | 1 | 312 | 155.5, 2.006 | 613.8, 0.508 | 1,386.0, 0.225 | 5,478.0, 0.057 |
| table-set-0 | 1 | 268 | 0.0, - | 0.0, - | 0.0, - | 57.8, 4.641 |
| framed-front | 1 | 266 | 494.5, 0.538 | 2,099.8, 0.127 | 4,481.8, 0.059 | 18,772.2, 0.014 |
| small-table | 3 | 84 | 22.3, 3.768 | 91.8, 0.915 | 201.5, 0.417 | 758.0, 0.111 |
| troll-standin | 1 | 238 | 114.0, 2.088 | 438.0, 0.543 | 990.8, 0.24 | 3,997.8, 0.06 |
| lumber-stack | 1 | 216 | 119.8, 1.804 | 488.0, 0.443 | 1,106.5, 0.195 | 4,376.0, 0.049 |
| tea-front | 1 | 196 | 486.2, 0.403 | 1,924.8, 0.102 | 4,355.8, 0.045 | 17,444.2, 0.011 |
| awning-store | 1 | 192 | 336.8, 0.57 | 1,348.5, 0.142 | 3,050.5, 0.063 | 12,257.5, 0.016 |
| awning-hardware | 1 | 192 | 337.2, 0.569 | 1,341.0, 0.143 | 3,052.0, 0.063 | 12,330.0, 0.016 |
| tea-awning | 1 | 180 | 7.5, 24.0 | 25.5, 7.059 | 54.2, 3.318 | 234.5, 0.768 |
| table-set-2 | 1 | 180 | 0.0, - | 0.0, - | 0.0, - | 43.0, 4.186 |
| awning-boots | 1 | 168 | 282.5, 0.595 | 1,174.2, 0.143 | 2,646.0, 0.063 | 10,677.0, 0.016 |
| sawhorse | 2 | 84 | 13.8, 6.109 | 48.1, 1.745 | 111.1, 0.756 | 442.1, 0.19 |
| bread-board | 1 | 160 | 4.8, 33.684 | 19.0, 8.421 | 43.2, 3.699 | 170.8, 0.937 |
| lizardkin-standin | 1 | 160 | 35.8, 4.476 | 145.0, 1.103 | 324.8, 0.493 | 1,288.5, 0.124 |
| kettle | 1 | 152 | 3.5, 43.429 | 13.8, 11.055 | 30.0, 5.067 | 119.0, 1.277 |
| loaf-basket | 1 | 144 | 4.2, 33.882 | 19.5, 7.385 | 43.5, 3.31 | 174.0, 0.828 |
| tea-caddies | 1 | 144 | 5.2, 27.429 | 23.8, 6.063 | 50.0, 2.88 | 206.5, 0.697 |
| hitching-rail | 3 | 48 | 28.0, 1.714 | 110.5, 0.434 | 248.0, 0.194 | 1,016.2, 0.047 |
| shop-store-card | 1 | 122 | 2,972.0, 0.041 | 11,845.5, 0.01 | 26,698.2, 0.005 | 106,558.8, 0.001 |
| shop-hardware-card | 1 | 122 | 2,909.0, 0.042 | 11,638.0, 0.01 | 26,197.0, 0.005 | 104,866.5, 0.001 |
| shop-boots-card | 1 | 122 | 2,305.0, 0.053 | 9,236.8, 0.013 | 20,784.8, 0.006 | 83,039.2, 0.001 |
| bench | 2 | 60 | 26.2, 2.286 | 110.0, 0.545 | 250.6, 0.239 | 989.9, 0.061 |
| big-table | 1 | 108 | 126.2, 0.855 | 503.2, 0.215 | 1,122.8, 0.096 | 4,478.8, 0.024 |
| stove | 1 | 96 | 62.8, 1.53 | 257.8, 0.372 | 603.0, 0.159 | 2,404.8, 0.04 |
| water-trough | 1 | 96 | 34.8, 2.763 | 134.8, 0.712 | 307.0, 0.313 | 1,215.2, 0.079 |
| crossing | 1 | 72 | 129.0, 0.558 | 508.8, 0.142 | 1,156.5, 0.062 | 4,562.2, 0.016 |
| sun-bench | 1 | 72 | 12.2, 5.878 | 49.0, 1.469 | 107.0, 0.673 | 434.2, 0.166 |
| big-bench | 1 | 60 | 45.5, 1.319 | 184.2, 0.326 | 408.5, 0.147 | 1,631.5, 0.037 |
| window-seat | 1 | 60 | 104.5, 0.574 | 416.0, 0.144 | 931.8, 0.064 | 3,733.5, 0.016 |
| menu-board | 1 | 50 | 22.2, 2.247 | 90.2, 0.554 | 209.2, 0.239 | 823.5, 0.061 |
| plank | 1 | 12 | 20.8, 0.578 | 68.5, 0.175 | 164.8, 0.073 | 661.5, 0.018 |
| teapot-shelves-card | 1 | 2 | 111.0, 0.018 | 469.2, 0.004 | 1,011.0, 0.002 | 0.0, - |
| cup-rack-card | 1 | 2 | 128.2, 0.016 | 496.8, 0.004 | 1,117.0, 0.002 | 0.0, - |
| cups-tray-card | 1 | 2 | 9.0, 0.222 | 36.5, 0.055 | 81.2, 0.025 | 0.0, - |
| troll-set-card | 1 | 2 | 2.2, 0.889 | 13.8, 0.145 | 32.2, 0.062 | 0.0, - |
| table-set-0-card | 1 | 2 | 1.0, 2.0 | 6.0, 0.333 | 14.0, 0.143 | 0.0, - |
| table-set-1-card | 1 | 2 | 1.0, 2.0 | 7.0, 0.286 | 18.2, 0.11 | 0.0, - |
| table-set-2-card | 1 | 2 | 0.0, - | 3.5, 0.571 | 10.0, 0.2 | 0.0, - |

# Round five: dollhouse impostors

From `evidence/efficiency/impostors/results.json` (`python3 carpentry/impostor_measure.py --port 8076`, tables by
`carpentry/impostor_report.py`). The street on a 390 by 844 phone at DPR 3 (the picture is 390 by 436 pixels), mid-afternoon
(dusk 0.3), the ground floor cut away, unless it says otherwise. The ways:
- **baseline:** the meshes, as before.
- **compact:** C, the meshes with compact toon sheets.
- **pieces:** A, every still piece a picture on one atlas.
- **backdrop:** B, the whole still level one picture, in tiles.
- **hybrid:** B out to Room, the meshes from Close in.

A, B and the hybrid also draw the toons compact.

"Differs visibly" is the share of pixels more than dE 15 apart (CIE Lab), against the meshes in the same page. "At all"
is the share with any change. The frame times were taken in turns in one page while the machine was loaded (load average
5 to 7 on 10 cores). Read them as a guide.

## The numbers at each zoom (view 0; difference: the worst of the four views)

| Zoom | Way | draws | triangles | memory MB (impostors, toons) | memory MB if the meshes went | differs visibly (at all) | frame ms: meshes, impostors |
|---|---|---|---|---|---|---|---|
| Board (8) | baseline | 17 | 22,150 | 21.0 (0.0, 12.8) | - | - | - |
| Board (8) | compact | 17 | 22,150 | 8.5 (0.0, 0.2) | - | - | - |
| Board (8) | pieces | 9 | 6,866 | 9.4 (1.0, 0.2) | 4.9 | 0.03% (0.1%) | 1.0, 0.7 |
| Board (8) | backdrop | 7 | 340 | 10.8 (2.4, 0.2) | 6.0 | 0.03% (1.5%) | 1.1, 0.6 |
| Board (8) | hybrid | 7 | 340 | 10.8 (2.4, 0.2) | 6.0 | 0.03% (1.5%) | 1.1, 0.7 |
| Plan (16) | baseline | 17 | 22,150 | 21.0 (0.0, 12.8) | - | - | - |
| Plan (16) | compact | 17 | 22,150 | 9.2 (0.0, 0.9) | - | - | - |
| Plan (16) | pieces | 9 | 6,868 | 11.7 (2.5, 0.9) | 7.2 | 0.37% (0.5%) | 1.2, 0.7 |
| Plan (16) | backdrop | 7 | 346 | 11.6 (2.4, 0.9) | 6.7 | 0.06% (1.8%) | 1.2, 0.7 |
| Plan (16) | hybrid | 7 | 346 | 11.6 (2.4, 0.9) | 6.7 | 0.06% (1.8%) | 1.2, 0.7 |
| Room (24) | baseline | 17 | 22,150 | 21.0 (0.0, 12.8) | - | - | - |
| Room (24) | compact | 17 | 22,150 | 9.0 (0.0, 0.8) | - | - | - |
| Room (24) | pieces | 9 | 6,868 | 14.6 (4.5, 1.8) | 10.0 | 0.06% (0.6%) | 1.3, 0.8 |
| Room (24) | backdrop | 7 | 346 | 12.4 (2.4, 1.8) | 7.6 | 0.06% (2.2%) | 1.3, 0.7 |
| Room (24) | hybrid | 7 | 346 | 12.4 (2.4, 1.8) | 7.6 | 0.06% (2.2%) | 1.3, 0.7 |
| Close (48) | baseline | 10 | 22,136 | 21.0 (0.0, 12.8) | - | - | - |
| Close (48) | compact | 10 | 22,136 | 11.4 (0.0, 3.2) | - | - | - |
| Close (48) | pieces | 10 | 6,868 | 28.7 (17.3, 3.2) | 24.2 | 0.06% (0.3%) | 1.5, 0.8 |
| Close (48) | backdrop | 7 | 340 | 13.8 (2.4, 3.2) | 9.0 | 0.05% (3.5%) | 1.4, 0.7 |
| Close (48) | hybrid | 10 | 22,136 | 13.8 (2.4, 3.2) | - | 0.00% (0.0%) | 1.5, 1.5 |
| Detail (64) | baseline | 10 | 22,136 | 21.0 (0.0, 12.8) | - | - | - |
| Detail (64) | compact | 10 | 22,136 | 11.4 (0.0, 3.2) | - | - | - |
| Detail (64) | pieces | 10 | 6,868 | 38.4 (26.5, 3.7) | 33.9 | 0.03% (0.5%) | 1.3, 0.8 |
| Detail (64) | backdrop | 7 | 340 | 14.3 (2.4, 3.7) | 9.5 | 0.01% (4.1%) | 1.4, 0.7 |
| Detail (64) | hybrid | 10 | 22,136 | 13.8 (2.4, 3.2) | - | 0.00% (0.0%) | 1.4, 1.4 |
| Macro (96) | baseline | 10 | 22,136 | 21.0 (0.0, 12.8) | - | - | - |
| Macro (96) | compact | 10 | 22,136 | 11.4 (0.0, 3.2) | - | - | - |
| Macro (96) | pieces | 12 | 6,868 | 68.4 (57.0, 3.2) | 63.9 | 0.29% (0.5%) | 1.4, 0.8 |
| Macro (96) | backdrop | 7 | 346 | 13.8 (2.4, 3.2) | 9.0 | 0.25% (4.6%) | 1.5, 0.7 |
| Macro (96) | hybrid | 10 | 22,136 | 13.8 (2.4, 3.2) | - | 0.00% (0.0%) | 1.5, 1.4 |

## What the bake made (a view; B: one cutaway)

| Zoom | A atlas: MB on the card, KB to fetch, share of texels used | B, all tiles: MB if all were held, KB to fetch | B tiles |
|---|---|---|---|
| 8 | 0.92, 42, 46% | 2.88, 61 | 11 |
| 12 | 1.70, 72, 53% | 4.33, 104 | 16 |
| 16 | 2.49, 107, 63% | 7.08, 159 | 27 |
| 24 | 4.49, 242, 76% | 12.98, 314 | 49 |
| 48 | 17.28, 615, 77% | 42.86, 965 | 163 |
| 64 | 26.65, 895, 88% | 70.78, 1526 | 270 |
| 96 | 56.93, 1476, 92% | 152.90, 2874 | 583 |

On disk: A 13.8 MB, B 48.3 MB in all; out to Room (8-24) A 1.9 MB, B 5.2 MB. Bake: 304.3 s (counting 43.1 s, picturing and encoding 260.3 s), 25380 renders. Palette 987 colours, 1024 facings (of 256,539 facings counted; 0.74% of pixels moved to a near facing).

## Bytes fetched (KB, over the wire)

| Way | at open | after every zoom and view | of it: impostors, toon sheets, meshes |
|---|---|---|---|
| baseline | 2312 | 2312 | 0, 2148, 119 |
| compact | 935 | 3094 | 0, 2930, 119 |
| pieces | 1860 | 24757 | 18973, 5621, 119 |
| backdrop | 1382 | 4946 | 2606, 2177, 119 |
| hybrid | 1254 | 6363 | 1736, 4464, 119 |

## Elsewhere (Plan, view 0)

| Way | dusk (0.9) | roofs on | the troll at Close | mid-turn: draws, impostors on? | mid-zoom | one-pixel pan, Plan: meshes, impostors | Close |
|---|---|---|---|---|---|---|---|
| pieces | 0.11% (0.3%) | 0.09% (0.2%) | 0.00% (0.6%) | 10, False | 17, False | 0.004%, 0.000% | 0.021%, 0.012% |
| backdrop | 0.11% (2.5%) | 0.05% (1.5%) | 0.00% (2.6%) | 10, False | 17, False | 0.004%, 0.000% | 0.021%, 0.000% |
| hybrid | 0.11% (2.5%) | 0.05% (1.5%) | 0.00% (0.0%) | 10, False | 17, False | 0.004%, 0.000% | 0.021%, 0.021% |

## C: the toons' sheets

| Toon | sheet now MB | compact, every size MB | compact, by size MB | KB to fetch: now, compact |
|---|---|---|---|---|
| troll | 6.28 | 2.05 | 48: 1.07, 32: 0.49, 24: 0.27, 16: 0.12, 12: 0.07, 8: 0.03 | 1112, 504 |
| pirate-deckhand | 3.25 | 1.05 | 48: 0.55, 32: 0.25, 24: 0.14, 16: 0.06, 12: 0.04, 8: 0.02 | 466, 247 |
| lizardkin | 3.25 | 1.05 | 48: 0.55, 32: 0.25, 24: 0.14, 16: 0.06, 12: 0.04, 8: 0.02 | 512, 265 |

The three toons' sheets on the card, at each zoom: board 0.21 MB (baseline 12.78), plan 0.94 MB (baseline 12.78), room 0.80 MB (baseline 12.78), close 3.16 MB (baseline 12.78), detail 3.16 MB (baseline 12.78), macro 3.16 MB (baseline 12.78).

How different the compact toons look (share of the toons' own pixels): plan@0.3 3.3% visibly (11% at all), close@0.3 4.0% visibly (13% at all), close@0.9 2.1% visibly (15% at all), macro@0.3 4.3% visibly (14% at all).

## A, piece by piece: its triangles against its picture (one view: KB on the card)

| Piece | triangles | Plan (16) KB | Room (24) KB | Close (48) KB | triangles per KB (the first zoom it is drawn at) |
|---|---|---|---|---|---|
| fern-clump | 596 | 1.5 | 2.9 | 9.6 | 1025.8 |
| shrub-round | 499 | 1.7 | 3.1 | 10.7 | 783.4 |
| kettle | 152 | 0.4 | 0.6 | 1.6 | 700.5 |
| woodpile-summer | 598 | 3.0 | 5.7 | 20.0 | 585.1 |
| loaf-basket | 144 | 0.6 | 1.1 | 3.3 | 450.0 |
| bread-board | 160 | 0.8 | 1.3 | 3.8 | 449.4 |
| barrel | 176 | 1.2 | 2.2 | 7.1 | 376.1 |
| tea-caddies | 144 | 0.8 | 1.5 | 4.6 | 363.6 |
| box | 132 | 1.2 | 2.1 | 6.6 | 272.7 |
| stool | 76 | 0.6 | 1.1 | 3.0 | 263.9 |
| tree-fir | 699 | 9.3 | 20.0 | 74.2 | 243.1 |
| tree-birch | 592 | 8.1 | 16.8 | 61.5 | 236.6 |
| cups-tray | 732 | 0.0 | 0.0 | 4.6 | 158.2 (from 48) |
| sawhorse | 84 | 1.5 | 2.7 | 9.1 | 140.0 |
| tree-broadleaf | 638 | 15.9 | 34.0 | 128.2 | 136.9 |
| table-set-0 | 268 | 0.0 | 0.0 | 2.1 | 126.7 (from 48) |
| table-set-1 | 388 | 0.0 | 0.0 | 3.4 | 115.5 (from 48) |
| lumber-stack | 216 | 6.0 | 12.6 | 45.4 | 111.1 |
| small-table | 84 | 2.2 | 4.2 | 14.3 | 105.3 |
| water-trough | 96 | 2.7 | 5.5 | 19.0 | 99.1 |
| counter | 312 | 12.3 | 26.1 | 98.2 | 85.8 |
| lamp-post | 84 | 2.7 | 5.4 | 17.9 | 85.7 |
| bench | 60 | 2.0 | 3.9 | 13.3 | 80.0 |
| table-set-2 | 180 | 0.0 | 0.0 | 2.3 | 77.4 (from 48) |
| menu-board | 50 | 1.9 | 3.7 | 12.3 | 71.0 |
| sun-bench | 72 | 3.1 | 6.0 | 21.2 | 69.0 |
| troll-set | 328 | 0.0 | 0.0 | 4.8 | 67.9 (from 48) |
| stove | 96 | 4.8 | 9.9 | 35.1 | 60.5 |
| big-table | 108 | 6.2 | 12.8 | 47.0 | 55.4 |
| big-bench | 60 | 3.6 | 7.3 | 25.8 | 49.3 |
| framed-front | 266 | 29.2 | 63.4 | 243.7 | 32.8 |
| window-seat | 60 | 5.9 | 12.1 | 44.1 | 31.6 |
| hitching-rail | 48 | 5.8 | 11.9 | 43.5 | 26.6 |
| teapot-shelves | 1,848 | 0.0 | 0.0 | 72.0 | 25.7 (from 48) |
| cup-rack | 968 | 0.0 | 0.0 | 41.1 | 23.5 (from 48) |
| awning-boots | 168 | 27.5 | 59.4 | 227.2 | 21.5 |
| awning-hardware | 192 | 33.2 | 72.2 | 277.9 | 20.8 |
| awning-store | 192 | 33.3 | 72.5 | 279.2 | 20.7 |
| tea-awning | 180 | 32.2 | 69.5 | 268.1 | 20.2 |
| crossing | 72 | 12.3 | 25.6 | 97.0 | 19.8 |
| tea-front | 196 | 49.3 | 107.3 | 416.4 | 14.6 |
| plank | 12 | 2.9 | 5.4 | 18.8 | 11.8 |
| walk-south | 840 | 465.9 | 1035.8 | 4103.1 | 7.0 |
| shop-boots-card | 122 | 70.7 | 154.8 | 603.0 | 6.4 |
| walk-north | 684 | 465.4 | 1035.8 | 4101.7 | 5.7 |
| shop-hardware-card | 122 | 86.2 | 189.1 | 739.9 | 5.3 |
| shop-store-card | 122 | 87.5 | 192.9 | 754.1 | 5.2 |
| table-set-0-card | 2 | 1.1 | 1.9 | 0.0 | 3.8 |
| table-set-1-card | 2 | 1.1 | 1.9 | 0.0 | 3.8 |
| cups-tray-card | 2 | 1.2 | 1.9 | 0.0 | 3.2 |
| table-set-2-card | 2 | 0.9 | 1.6 | 0.0 | 2.6 (from 12) |
| troll-set-card | 2 | 1.8 | 3.1 | 0.0 | 2.4 |
| cup-rack-card | 2 | 8.4 | 17.5 | 0.0 | 0.7 |
| teapot-shelves-card | 2 | 9.9 | 20.7 | 0.0 | 0.6 |
