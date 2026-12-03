# The carpentry studio, measured

From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views.

## One workbench, five ways

The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| TRELLIS, as made | 1,298 | 260.0; 4.992; 70%; 0.141; 9 | 578.8; 2.243; 68%; 0.305; 8 | 2334.2; 0.556; 66%; 1.179; 7 | 9348.0; 0.139; 64%; 4.605; 6 |
| TRELLIS, re-mapped to oak | 1,298 | 259.8; 4.997; 67%; 0.134; 13 | 580.0; 2.238; 66%; 0.295; 10 | 2353.0; 0.552; 64%; 1.165; 10 | 9400.8; 0.138; 63%; 4.562; 10 |
| Kit, flat blocks | 192 | 301.0; 0.638; 68%; 1.07; 8 | 690.8; 0.278; 69%; 2.471; 9 | 2771.0; 0.069; 65%; 9.405; 7 | 10945.5; 0.018; 66%; 37.347; 8 |
| Kit, pixel grain | 192 | 341.0; 0.563; 70%; 1.246; 12 | 775.5; 0.248; 71%; 2.857; 10 | 3110.2; 0.062; 68%; 11.097; 7 | 12401.8; 0.015; 67%; 43.551; 8 |
| Kit, textured | 192 | 340.8; 0.563; 72%; 1.269; 9 | 769.5; 0.25; 68%; 2.719; 10 | 3078.8; 0.062; 64%; 10.302; 6 | 12221.2; 0.016; 64%; 40.625; 7 |

## Lattice three ways

Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 383.8; 2.981; 90%; 0.304; 12 | 862.2; 1.327; 90%; 0.679; 11 | 3464.5; 0.33; 89%; 2.709; 11 | 13840.2; 0.083; 89%; 10.788; 11 |
| Arbor, thin boxes | 652 | 531.2; 1.227; 85%; 0.694; 7 | 1192.8; 0.547; 81%; 1.481; 12 | 4744.5; 0.137; 78%; 5.689; 12 | 18581.8; 0.035; 77%; 21.875; 13 |
| Arbor, pixel card | 272 | 526.4; 0.517; 88%; 1.702; 6 | 1164.5; 0.234; 89%; 3.796; 12 | 4247.1; 0.064; 85%; 13.264; 15 | 17161.1; 0.016; 81%; 51.173; 13 |
| Arbor, decal | 276 | 647.5; 0.426; 87%; 2.041; 10 | 1443.0; 0.191; 85%; 4.446; 11 | 5810.5; 0.048; 84%; 17.767; 12 | 23014.8; 0.012; 83%; 69.58; 11 |
| Trellis panel, pixel card | 50 | 257.5; 0.194; 75%; 3.884; 7 | 475.5; 0.105; 84%; 8.038; 6 | 1558.8; 0.032; 83%; 25.91; 10 | 6239.5; 0.008; 81%; 100.869; 11 |
| Rope net, thin boxes | 312 | 261.5; 1.193; 88%; 0.74; 10 | 576.0; 0.542; 86%; 1.592; 9 | 2336.0; 0.134; 85%; 6.383; 11 | 9358.5; 0.033; 85%; 25.53; 12 |
| Rope net, pixel card | 26 | 380.5; 0.068; 84%; 12.279; 6 | 684.2; 0.038; 81%; 21.408; 8 | 2024.2; 0.013; 93%; 72.133; 10 | 7968.5; 0.003; 93%; 284.178; 9 |
| Rope net, decal | 28 | 624.2; 0.045; 68%; 15.195; 5 | 1397.0; 0.02; 62%; 30.777; 5 | 5596.2; 0.005; 41%; 82.19; 4 | 22384.8; 0.001; 42%; 332.966; 6 |

## Turned and hybrid

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Barrel, lathe | 176 | 124.3; 1.416; 61%; 0.433; 16 | 279.1; 0.631; 63%; 0.997; 13 | 1117.0; 0.158; 57%; 3.623; 14 | 4465.7; 0.039; 56%; 14.255; 14 |
| Capstan, lathe | 200 | 185.9; 1.076; 87%; 0.809; 8 | 405.4; 0.493; 88%; 1.79; 10 | 1647.9; 0.121; 84%; 6.966; 9 | 6552.2; 0.031; 84%; 27.636; 9 |
| Spindle, lathe | 68 | 13.8; 4.945; 36%; 0.074; 6 | 31.0; 2.194; 22%; 0.098; 6 | 119.0; 0.571; 61%; 1.06; 10 | 449.8; 0.151; 59%; 3.899; 7 |
| Table on turned legs | 252 | 159.5; 1.58; 56%; 0.358; 8 | 355.2; 0.709; 59%; 0.831; 8 | 1439.9; 0.175; 58%; 3.293; 7 | 5744.8; 0.044; 56%; 12.783; 8 |
| Table top for the TRELLIS legs, kit | 84 | 124.5; 0.675; 22%; 0.33; 7 | 284.5; 0.295; 43%; 1.441; 7 | 1117.0; 0.075; 42%; 5.553; 5 | 4472.0; 0.019; 39%; 20.986; 5 |
| Chair, kit | 120 | 55.9; 2.146; 70%; 0.324; 10 | 128.0; 0.938; 80%; 0.852; 11 | 508.2; 0.236; 70%; 2.958; 15 | 2030.8; 0.059; 65%; 11.034; 12 |
| Boat on stocks, kit | 500 | 691.2; 0.723; 66%; 0.907; 10 | 1539.8; 0.325; 66%; 2.044; 11 | 6174.8; 0.081; 64%; 7.857; 11 | 24753.8; 0.02; 64%; 31.518; 11 |
| Lumber rack, kit | 432 | 634.2; 0.681; 73%; 1.072; 13 | 1429.0; 0.302; 76%; 2.516; 13 | 5688.5; 0.076; 77%; 10.173; 13 | 22911.2; 0.019; 77%; 40.977; 11 |
| Tool wall, kit | 212 | 129.2; 1.64; 46%; 0.282; 8 | 288.8; 0.734; 37%; 0.508; 7 | 1178.2; 0.18; 38%; 2.096; 4 | 4658.2; 0.046; 36%; 8.027; 4 |
| Lathe, kit | 180 | 197.2; 0.913; 82%; 0.902; 9 | 457.8; 0.393; 77%; 1.964; 12 | 1798.0; 0.1; 77%; 7.689; 12 | 7373.2; 0.024; 74%; 30.387; 10 |

## TRELLIS for form, against the kit

Each TRELLIS piece is form only: its own wood colours re-mapped by brightness onto the species named. The hybrid table is the kit top plus four instances of one TRELLIS leg.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Capstan, lathe | 200 | 185.9; 1.076; 87%; 0.809; 8 | 405.4; 0.493; 88%; 1.79; 10 | 1647.9; 0.121; 84%; 6.966; 9 | 6552.2; 0.031; 84%; 27.636; 9 |
| Capstan, TRELLIS (re-mapped to oak) | 428 | 134.2; 3.188; 78%; 0.246; 10 | 302.9; 1.413; 76%; 0.542; 10 | 1214.8; 0.352; 76%; 2.169; 7 | 4857.1; 0.088; 75%; 8.518; 7 |
| Barrel, lathe | 176 | 124.3; 1.416; 61%; 0.433; 16 | 279.1; 0.631; 63%; 0.997; 13 | 1117.0; 0.158; 57%; 3.623; 14 | 4465.7; 0.039; 56%; 14.255; 14 |
| Barrel, TRELLIS (re-mapped to oak): the control | 310 | 174.9; 1.773; 67%; 0.377; 12 | 387.0; 0.801; 68%; 0.851; 11 | 1555.9; 0.199; 68%; 3.397; 11 | 6217.2; 0.05; 67%; 13.408; 11 |
| Chair, kit | 120 | 55.9; 2.146; 70%; 0.324; 10 | 128.0; 0.938; 80%; 0.852; 11 | 508.2; 0.236; 70%; 2.958; 15 | 2030.8; 0.059; 65%; 11.034; 12 |
| Chair with a carved back, TRELLIS (walnut) | 576 | 128.1; 4.496; 56%; 0.123; 6 | 290.4; 1.984; 56%; 0.28; 5 | 1159.8; 0.497; 54%; 1.087; 5 | 4630.8; 0.124; 54%; 4.328; 5 |
| Arbor, pixel card (kit) | 272 | 526.4; 0.517; 88%; 1.702; 6 | 1164.5; 0.234; 89%; 3.796; 12 | 4247.1; 0.064; 85%; 13.264; 15 | 17161.1; 0.016; 81%; 51.173; 13 |
| Arbor with a scrolled top, TRELLIS (weathered) | 900 | 660.0; 1.364; 67%; 0.491; 11 | 1483.2; 0.607; 64%; 1.063; 10 | 5984.9; 0.15; 64%; 4.28; 11 | 23978.5; 0.038; 64%; 17.031; 11 |
| Ship's wheel, TRELLIS (oak): thin spokes | 898 | 105.9; 8.482; 71%; 0.083; 15 | 239.6; 3.748; 71%; 0.188; 14 | 951.5; 0.944; 66%; 0.699; 15 | 3815.1; 0.235; 60%; 2.571; 16 |
| Figurehead, TRELLIS (cream paint) | 806 | 137.7; 5.855; 77%; 0.132; 12 | 308.2; 2.615; 75%; 0.286; 12 | 1240.6; 0.65; 71%; 1.095; 10 | 4947.6; 0.163; 71%; 4.366; 12 |
| Cabriole leg, TRELLIS (walnut), one of four | 300 | 18.9; 15.831; 70%; 0.044; 9 | 41.5; 7.22; 74%; 0.102; 8 | 168.8; 1.777; 68%; 0.381; 10 | 674.6; 0.445; 67%; 1.498; 9 |
| Table top for the legs, kit | 84 | 124.5; 0.675; 22%; 0.33; 7 | 284.5; 0.295; 43%; 1.441; 7 | 1117.0; 0.075; 42%; 5.553; 5 | 4472.0; 0.019; 39%; 20.986; 5 |
| Table on turned legs, kit | 252 | 159.5; 1.58; 56%; 0.358; 8 | 355.2; 0.709; 59%; 0.831; 8 | 1439.9; 0.175; 58%; 3.293; 7 | 5744.8; 0.044; 56%; 12.783; 8 |

# Round two: the halls

Each cell: pixels one piece covers; triangles per pixel; the share a 12-triangle box gets wrong; bytes held per pixel. Pairs: the share of the two builds' pixels that differ visibly (dE 15), the silhouette part in brackets. Mean of the four views.

## The joinery hall: swap by zoom

The far half is drawn at Board and Plan, the near half from Room in (the swap at 24 px a metre). The pop is the near-against-far difference at the zoom the swap happens.

| Piece | triangles | Board (12) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Turned table, always full | 252 | 92 px; 2.743; 57%; 296 B | 160 px; 1.58; 56%; 171 B | 355 px; 0.709; 59%; 77 B | 1440 px; 0.175; 58%; 19 B |
| Turned table, far half (posts) | 108 | 102 px; 1.064; 54%; 115 B | 185 px; 0.585; 48%; 63 B | - | - |
| Turned table, near half | 252 | - | - | 349 px; 0.722; 68%; 78 B | 1427 px; 0.177; 65%; 19 B |
| Barrel, always full | 176 | 70 px; 2.523; 62%; 296 B | 124 px; 1.416; 61%; 166 B | 279 px; 0.631; 63%; 74 B | 1117 px; 0.158; 57%; 18 B |
| Barrel, far half (a post) | 60 | 115 px; 0.522; 8%; 56 B | 210 px; 0.286; 9%; 31 B | - | - |
| Barrel, near half | 176 | - | - | 293 px; 0.6; 62%; 65 B | 1178 px; 0.149; 58%; 16 B |
| Figurehead, always full | 806 | 78 px; 10.367; 80%; 592 B | 138 px; 5.855; 77%; 334 B | 308 px; 2.615; 75%; 149 B | 1241 px; 0.65; 71%; 37 B |
| Figurehead, far half (TRELLIS at 200) | 200 | 72 px; 2.787; 84%; 365 B | 130 px; 1.544; 81%; 202 B | - | - |
| Figurehead, near half | 806 | - | - | 306 px; 2.634; 79%; 298 B | 1220 px; 0.661; 76%; 75 B |
| Ship's wheel, always full | 898 | 60 px; 15.029; 72%; 1269 B | 106 px; 8.482; 71%; 716 B | 240 px; 3.748; 71%; 316 B | 952 px; 0.944; 66%; 80 B |
| Ship's wheel, far half (TRELLIS at 240, lumps) | 240 | 52 px; 4.571; 74%; 609 B | 96 px; 2.494; 68%; 332 B | - | - |
| Ship's wheel, near half | 898 | - | - | 219 px; 4.1; 67%; 500 B | 887 px; 1.012; 64%; 124 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Turned table: near against far (the pop) | 30% (14%) | 32% (15%) | 45% (17%) | 45% (16%) |
| Barrel: near against far | 64% (34%) | 64% (34%) | 56% (30%) | 52% (30%) |
| Figurehead: near against far | 21% (7%) | 21% (5%) | 21% (6%) | 22% (6%) |
| Ship's wheel: near against far | 31% (11%) | 31% (6%) | 30% (6%) | 33% (6%) |

## The paint shop: flat cards from 3D pieces

A card is one quad (2 triangles) and its sheet: every size the toons use (48, 32, 24, 16, 12, 8 px a metre), each corner; lit by the room from its baked facing, as the toons are.

| Piece | triangles | Board (12) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Ship's wheel, mesh | 898 | 59 px; 15.285; 79%; 1866 B | 106 px; 8.472; 80%; 1034 B | 240 px; 3.738; 79%; 456 B | 952 px; 0.944; 79%; 115 B |
| Ship's wheel, card, four views | 2 | 60 px; 0.033; 78%; 2630 B | 106 px; 0.019; 81%; 1489 B | 232 px; 0.009; 81%; 679 B | 930 px; 0.002; 79%; 170 B |
| Ship's wheel, card, two views and mirrors | 2 | 46 px; 0.043; 79%; 1716 B | 82 px; 0.024; 82%; 970 B | 182 px; 0.011; 82%; 440 B | 731 px; 0.003; 80%; 109 B |
| Figurehead, mesh | 806 | 80 px; 10.044; 79%; 1135 B | 140 px; 5.757; 78%; 650 B | 317 px; 2.541; 74%; 287 B | 1266 px; 0.637; 72%; 72 B |
| Figurehead, card, four views | 2 | 81 px; 0.025; 77%; 2695 B | 144 px; 0.014; 73%; 1514 B | 320 px; 0.006; 73%; 681 B | 1274 px; 0.002; 70%; 171 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Ship's wheel: mesh against card | 40% (13%) | 34% (9%) | 37% (11%) | 24% (8%) |
| Ship's wheel: mesh against the two-view card | 42% (16%) | 36% (9%) | 37% (10%) | 26% (7%) |
| Figurehead: mesh against card | 20% (8%) | 18% (6%) | 9% (2%) | 10% (3%) |

## The mould loft: TRELLIS for the shape, a recipe for the build

The lofted recipe is made by carpentry/loft.py from the cleaned TRELLIS mesh with no hand tuning: rings by height, bars where the shape stands out, iron where it is painted dark.

| Piece | triangles | Board (12) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Barrel, TRELLIS | 310 | 97 px; 3.184; 72%; 438 B | 175 px; 1.773; 67%; 244 B | 387 px; 0.801; 68%; 110 B | 1556 px; 0.199; 68%; 27 B |
| Barrel, lofted from it | 136 | 88 px; 1.541; 73%; 166 B | 158 px; 0.859; 70%; 93 B | 357 px; 0.381; 66%; 41 B | 1432 px; 0.095; 64%; 10 B |
| Barrel, hand recipe | 176 | 70 px; 2.523; 62%; 296 B | 124 px; 1.416; 61%; 166 B | 279 px; 0.631; 63%; 74 B | 1117 px; 0.158; 57%; 18 B |
| Capstan, TRELLIS | 428 | 76 px; 5.65; 79%; 636 B | 134 px; 3.188; 78%; 359 B | 303 px; 1.413; 76%; 159 B | 1215 px; 0.352; 76%; 40 B |
| Capstan, lofted from it | 200 | 72 px; 2.759; 75%; 298 B | 128 px; 1.562; 76%; 169 B | 288 px; 0.696; 74%; 75 B | 1147 px; 0.174; 72%; 19 B |
| Capstan, hand recipe | 200 | 100 px; 1.997; 88%; 236 B | 186 px; 1.076; 87%; 128 B | 405 px; 0.493; 88%; 58 B | 1648 px; 0.121; 84%; 14 B |
| Cabriole leg, TRELLIS | 300 | 11 px; 28.302; 66%; 1528 B | 19 px; 15.831; 70%; 855 B | 42 px; 7.22; 74%; 390 B | 169 px; 1.777; 68%; 96 B |
| Cabriole leg, lofted from it | 116 | 11 px; 10.791; 59%; 1165 B | 19 px; 6.187; 66%; 668 B | 41 px; 2.847; 64%; 307 B | 173 px; 0.671; 60%; 72 B |
| Turned leg, hand recipe | 56 | 6 px; 9.739; 52%; 1052 B | 8 px; 7.0; 50%; 756 B | 21 px; 2.635; 57%; 285 B | 89 px; 0.631; 56%; 68 B |

| Pair | Board | Plan | Room | Close |
|---|---|---|---|---|
| Barrel: TRELLIS against lofted | 59% (15%) | 60% (11%) | 63% (12%) | 65% (9%) |
| Barrel: TRELLIS against hand | 54% (22%) | 56% (19%) | 58% (20%) | 60% (19%) |
| Capstan: TRELLIS against lofted | 38% (12%) | 44% (17%) | 40% (14%) | 43% (14%) |
| Capstan: TRELLIS against hand | 66% (48%) | 69% (47%) | 66% (46%) | 69% (48%) |
| Leg: TRELLIS against lofted | 35% (28%) | 38% (22%) | 44% (20%) | 40% (17%) |
| Leg: TRELLIS against the hand-turned leg | 69% (67%) | 77% (74%) | 72% (64%) | 71% (63%) |

## The carving shed: recipe furniture, a TRELLIS ornament

A hybrid is two kinds: its recipe part and its TRELLIS ornament (the arbor has two tops).

| Piece | triangles | Board (12) | Plan (16) | Room (24) | Close (48) |
|---|---|---|---|---|---|
| Chair, recipe | 120 | 30 px; 4.0; 68%; 432 B | 56 px; 2.146; 70%; 232 B | 128 px; 0.938; 80%; 101 B | 508 px; 0.236; 70%; 26 B |
| Chair, TRELLIS carved | 576 | 72 px; 7.986; 56%; 763 B | 128 px; 4.496; 56%; 430 B | 290 px; 1.984; 56%; 190 B | 1160 px; 0.497; 54%; 48 B |
| Chair, recipe seat (the hybrid) | 84 | 16 px; 5.091; 64%; 550 B | 34 px; 2.471; 64%; 267 B | 74 px; 1.139; 64%; 123 B | 312 px; 0.269; 66%; 29 B |
| Chair, TRELLIS back cut off (the hybrid) | 288 | 19 px; 14.961; 32%; 4099 B | 33 px; 8.794; 47%; 2409 B | 76 px; 3.802; 46%; 1042 B | 308 px; 0.935; 40%; 256 B |
| Arbor, recipe with pixel cards | 272 | 336 px; 0.81; 85%; 88 B | 526 px; 0.517; 88%; 56 B | 1164 px; 0.234; 89%; 25 B | 4247 px; 0.064; 85%; 7 B |
| Arbor, TRELLIS scrolled | 900 | 366 px; 2.456; 69%; 167 B | 660 px; 1.364; 67%; 93 B | 1483 px; 0.607; 64%; 41 B | 5985 px; 0.15; 64%; 10 B |
| Arbor, recipe posts (the hybrid) | 76 | 273 px; 0.279; 80%; 30 B | 432 px; 0.176; 82%; 19 B | 870 px; 0.087; 80%; 9 B | 3178 px; 0.024; 79%; 3 B |
| Arbor, TRELLIS top cut off, one of two (the hybrid) | 262 | 103 px; 2.544; 56%; 409 B | 182 px; 1.438; 54%; 231 B | 409 px; 0.64; 53%; 103 B | 1635 px; 0.16; 51%; 26 B |

## The level, round one against round two (the halls added)

| | piece triangles | drawn at Plan | Plan tri/px | Room tri/px | page triangles | memory | draws |
|---|---|---|---|---|---|---|---|
| round one (boathouse and yard) | 21,704 | 21,704 | 1.556 | 0.699 | 26,567 | 10.4 MB | 8 |
| round two (and the four halls) | 33,048 | 30,916 | 1.619 | 0.768 | 44,615 | 11.8 MB | 11 |

## Old against new: the seven TRELLIS pieces, greybox then mesh

Greyboxes (tiers in the piece's profile, the proxy colour) from `evidence/efficiency/carpentry-greybox/`; meshes now. Plan and Room.

| Piece | greybox triangles | mesh triangles | Plan px: greybox, mesh | Plan tri/px: greybox, mesh | Plan earned: greybox, mesh | Room earned px/tri: greybox, mesh | colours at Room: greybox, mesh |
|---|---|---|---|---|---|---|---|
| carp-figurehead | 58 | 806 | 169.8, 137.7 | 0.342, 5.855 | 53%, 77% | 3.263, 0.286 | 9, 12 |
| carp-cabriole-leg | 58 | 300 | 17.6, 18.9 | 3.302, 15.831 | 16%, 70% | 0.245, 0.102 | 8, 8 |
| carp-chair-carved | 34 | 576 | 185.0, 128.1 | 0.184, 4.496 | 5%, 56% | 0.923, 0.28 | 8, 5 |
| carp-capstan | 58 | 428 | 294.5, 134.2 | 0.197, 3.188 | 54%, 78% | 5.92, 0.542 | 8, 10 |
| carp-ships-wheel | 34 | 898 | 210.0, 105.9 | 0.162, 8.482 | 31%, 71% | 4.086, 0.188 | 7, 14 |
| carp-arbor-scroll | 46 | 900 | 909.5, 660.0 | 0.051, 1.364 | 19%, 67% | 10.114, 1.063 | 5, 10 |
| carp-barrel | 34 | 310 | 184.8, 174.9 | 0.184, 1.773 | 34%, 67% | 3.414, 0.851 | 9, 11 |

| Level | piece triangles | Plan tri/px | Plan tri per earned px | Room tri/px | bytes/px at Plan | page memory |
|---|---|---|---|---|---|---|
| with greyboxes | 16,276 | 1.133 | 1.751 | 0.509 | 111.0 | 7.5 MB |
| with the meshes | 33,048 | 1.619 | 2.292 | 0.768 | 193.2 | 11.8 MB |

## Benches

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Log bench, TRELLIS as made | 484 | 91.2; 5.304; 57%; 0.107; 8 | 205.8; 2.352; 54%; 0.23; 10 | 816.0; 0.593; 56%; 0.943; 10 | 3272.0; 0.148; 54%; 3.665; 7 |
| Log bench, TRELLIS re-mapped to oak | 484 | 131.2; 3.688; 58%; 0.159; 10 | 296.2; 1.634; 59%; 0.361; 9 | 1187.0; 0.408; 59%; 1.45; 6 | 4734.8; 0.102; 59%; 5.769; 6 |
| Bench, kit | 60 | 104.8; 0.573; 54%; 0.935; 9 | 240.1; 0.25; 54%; 2.159; 10 | 955.1; 0.063; 50%; 7.911; 9 | 3738.6; 0.016; 48%; 30.229; 7 |

## The looks: the whole level in each

The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, as the toons are), four views, at that zoom only, 2 triangles a piece.

| Look | held for the wood's look | Plan: tri per earned px, oak to its ramp | Room: tri per earned px, oak to its ramp | Close: tri per earned px, oak to its ramp | Macro: tri per earned px, oak to its ramp |
|---|---|---|---|---|---|
| textured | a 64-texel grain tile per species: 0.15 MB | 2.169; dE 2.3 | 0.987; dE 2.3 | 0.261; dE 2.3 | 0.067; dE 2.3 |
| flat | nothing | 2.161; dE 1.8 | 0.985; dE 1.8 | 0.259; dE 1.8 | 0.066; dE 1.8 |
| grain | nothing (a few uniforms) | 2.161; dE 2.3 | 0.987; dE 2.3 | 0.259; dE 2.3 | 0.065; dE 2.3 |
| sprites (estimated) | one sheet per zoom | 1.28 MB for every kind, 2 triangles a piece | 2.45 MB for every kind, 2 triangles a piece | 8.13 MB for every kind, 2 triangles a piece | 29.42 MB for every kind, 2 triangles a piece |

## Coherence by species (at macro)

| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |
|---|---|---|---|
| oak | 24 | 1.8 | 5.6 (17.9) |
| pine | 6 | 1.6 | 8.0 (23.0) |
| walnut | 12 | 1.3 | 7.7 (32.2) |
| weathered | 12 | 2.8 | 4.7 (18.7) |
| painted | 1 | 3.3 | 0.0 (0.0) |
| painted:cream | 4 | 2.1 | 0.0 (0.0) |
| all | 58 | (best fit oak: 5.7) | 12.9 (25.9) |
| santa (baseline, all wood) | 14 | best fit pine: 11.2 | 11.5 (43.1) |
| pottery (baseline, all wood) | 3 | best fit oak: 10.0 | 4.4 (7.5) |

## The level beside the baselines

| Level | piece triangles | Board tri/px | Plan tri/px | Room tri/px | Close tri/px | Macro tri/px |
|---|---|---|---|---|---|---|
| carpentry | 33,048 | 2.847 | 1.619 | 0.768 | 0.194 | 0.049 |
| santa | 65,106 | 11.297 | 2.827 | 1.257 | 0.314 | 0.079 |
| pottery | 82,043 | 7.986 | 4.49 | 1.993 | 1.122 | 0.125 |
