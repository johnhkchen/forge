# The carpentry studio, measured

From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views.

## One workbench, five ways

The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| TRELLIS, as made | 1,298 | 258.8; 5.016; 73%; 0.145; 9 | 579.2; 2.241; 68%; 0.306; 7 | 2343.5; 0.554; 65%; 1.174; 7 | 9335.5; 0.139; 64%; 4.606; 6 |
| TRELLIS, re-mapped to oak | 1,298 | 261.8; 4.959; 70%; 0.141; 12 | 581.8; 2.231; 66%; 0.296; 10 | 2348.8; 0.553; 64%; 1.163; 10 | 9414.8; 0.138; 63%; 4.567; 10 |
| Kit, flat blocks | 192 | 300.2; 0.639; 73%; 1.147; 9 | 693.2; 0.277; 70%; 2.529; 9 | 2722.0; 0.071; 68%; 9.596; 9 | 11006.8; 0.017; 65%; 37.479; 9 |
| Kit, pixel grain | 192 | 343.8; 0.559; 77%; 1.375; 10 | 768.5; 0.25; 73%; 2.93; 11 | 3092.2; 0.062; 71%; 11.471; 7 | 12426.2; 0.015; 69%; 44.517; 7 |
| Kit, textured | 192 | 334.2; 0.574; 73%; 1.275; 8 | 767.8; 0.25; 72%; 2.878; 9 | 3032.5; 0.063; 72%; 11.31; 6 | 12317.2; 0.016; 69%; 44.052; 8 |

## Lattice three ways

Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 386.5; 2.96; 90%; 0.305; 11 | 863.0; 1.326; 91%; 0.684; 11 | 3468.0; 0.33; 90%; 2.712; 11 | 13833.8; 0.083; 89%; 10.799; 11 |
| Arbor, thin boxes | 652 | 507.0; 1.286; 90%; 0.697; 6 | 1176.2; 0.554; 84%; 1.521; 12 | 4688.5; 0.139; 81%; 5.796; 13 | 18907.5; 0.034; 79%; 23.013; 13 |
| Arbor, pixel card | 272 | 456.2; 0.596; 90%; 1.511; 5 | 1048.0; 0.26; 88%; 3.387; 10 | 3779.5; 0.072; 84%; 11.709; 13 | 15083.5; 0.018; 81%; 44.859; 12 |
| Arbor, decal | 276 | 667.0; 0.414; 85%; 2.06; 12 | 1438.2; 0.192; 86%; 4.462; 13 | 5762.2; 0.048; 86%; 17.923; 11 | 23191.2; 0.012; 84%; 70.355; 9 |
| Trellis panel, pixel card | 50 | 285.0; 0.175; 68%; 3.895; 7 | 468.8; 0.107; 84%; 7.898; 5 | 1568.8; 0.032; 83%; 26.168; 6 | 6195.0; 0.008; 80%; 99.783; 11 |
| Rope net, thin boxes | 312 | 277.5; 1.124; 88%; 0.784; 10 | 632.8; 0.493; 82%; 1.659; 11 | 2500.0; 0.125; 82%; 6.571; 10 | 9990.5; 0.031; 84%; 26.766; 12 |
| Rope net, pixel card | 26 | 383.0; 0.068; 90%; 13.219; 6 | 692.5; 0.038; 80%; 21.354; 11 | 2032.5; 0.013; 85%; 66.351; 13 | 8015.5; 0.003; 83%; 256.072; 10 |
| Rope net, decal | 28 | 624.2; 0.045; 62%; 13.911; 6 | 1397.0; 0.02; 60%; 30.028; 5 | 5596.2; 0.005; 42%; 82.918; 5 | 22368.5; 0.001; 41%; 330.984; 6 |

## Turned and hybrid

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Barrel, lathe | 176 | 119.8; 1.469; 61%; 0.413; 13 | 270.0; 0.652; 64%; 0.977; 13 | 1077.5; 0.163; 58%; 3.545; 10 | 4312.0; 0.041; 58%; 14.115; 10 |
| Capstan, lathe | 200 | 182.5; 1.096; 96%; 0.871; 14 | 402.8; 0.497; 94%; 1.897; 14 | 1629.0; 0.123; 94%; 7.642; 13 | 6430.9; 0.031; 93%; 29.945; 14 |
| Spindle, lathe | 68 | 13.8; 4.945; 41%; 0.083; 5 | 31.2; 2.176; 23%; 0.104; 6 | 117.5; 0.579; 60%; 1.035; 8 | 449.8; 0.151; 62%; 4.092; 6 |
| Table on turned legs | 252 | 160.8; 1.568; 68%; 0.432; 6 | 354.8; 0.71; 68%; 0.952; 7 | 1437.8; 0.175; 67%; 3.803; 8 | 5715.5; 0.044; 67%; 15.158; 7 |
| Table top for the TRELLIS legs, kit | 84 | 123.5; 0.68; 20%; 0.3; 8 | 283.5; 0.296; 39%; 1.315; 7 | 1116.8; 0.075; 41%; 5.393; 5 | 4468.8; 0.019; 40%; 21.337; 5 |
| Chair, kit | 120 | 59.6; 2.013; 78%; 0.387; 10 | 132.1; 0.908; 82%; 0.9; 10 | 523.8; 0.229; 82%; 3.577; 15 | 2101.9; 0.057; 78%; 13.572; 13 |
| Boat on stocks, kit | 500 | 676.0; 0.74; 67%; 0.903; 11 | 1544.2; 0.324; 68%; 2.103; 13 | 6153.5; 0.081; 68%; 8.318; 9 | 24755.2; 0.02; 66%; 32.726; 11 |
| Lumber rack, kit | 432 | 595.2; 0.726; 73%; 1.008; 16 | 1345.0; 0.321; 75%; 2.34; 11 | 5370.2; 0.08; 75%; 9.357; 13 | 21565.2; 0.02; 76%; 37.71; 12 |
| Tool wall, kit | 212 | 129.5; 1.637; 22%; 0.136; 6 | 288.8; 0.734; 28%; 0.383; 6 | 1164.8; 0.182; 28%; 1.521; 5 | 4665.5; 0.045; 28%; 6.228; 5 |
| Lathe, kit | 180 | 200.2; 0.899; 75%; 0.836; 11 | 462.2; 0.389; 66%; 1.701; 11 | 1809.5; 0.099; 65%; 6.526; 12 | 7322.2; 0.025; 63%; 25.739; 11 |

## TRELLIS for form, against the kit

Each TRELLIS piece is form only: its own wood colours re-mapped by brightness onto the species named. The hybrid table is the kit top plus four instances of one TRELLIS leg.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Capstan, lathe | 200 | 182.5; 1.096; 96%; 0.871; 14 | 402.8; 0.497; 94%; 1.897; 14 | 1629.0; 0.123; 94%; 7.642; 13 | 6430.9; 0.031; 93%; 29.945; 14 |
| Capstan, TRELLIS (re-mapped to oak) | 428 | 137.0; 3.124; 79%; 0.252; 11 | 301.5; 1.42; 78%; 0.546; 10 | 1216.2; 0.352; 76%; 2.175; 8 | 4854.0; 0.088; 76%; 8.61; 7 |
| Barrel, lathe | 176 | 119.8; 1.469; 61%; 0.413; 13 | 270.0; 0.652; 64%; 0.977; 13 | 1077.5; 0.163; 58%; 3.545; 10 | 4312.0; 0.041; 58%; 14.115; 10 |
| Barrel, TRELLIS (re-mapped to oak): the control | 310 | 170.2; 1.821; 70%; 0.386; 12 | 386.0; 0.803; 68%; 0.853; 10 | 1556.0; 0.199; 68%; 3.414; 11 | 6214.8; 0.05; 67%; 13.44; 11 |
| Chair, kit | 120 | 59.6; 2.013; 78%; 0.387; 10 | 132.1; 0.908; 82%; 0.9; 10 | 523.8; 0.229; 82%; 3.577; 15 | 2101.9; 0.057; 78%; 13.572; 13 |
| Chair with a carved back, TRELLIS (walnut) | 576 | 143.0; 4.028; 56%; 0.139; 6 | 323.2; 1.782; 56%; 0.314; 6 | 1290.2; 0.446; 54%; 1.219; 5 | 5167.8; 0.111; 54%; 4.845; 5 |
| Arbor, pixel card (kit) | 272 | 456.2; 0.596; 90%; 1.511; 5 | 1048.0; 0.26; 88%; 3.387; 10 | 3779.5; 0.072; 84%; 11.709; 13 | 15083.5; 0.018; 81%; 44.859; 12 |
| Arbor with a scrolled top, TRELLIS (weathered) | 900 | 610.8; 1.474; 69%; 0.469; 10 | 1375.2; 0.654; 66%; 1.011; 10 | 5524.2; 0.163; 65%; 4.014; 11 | 22059.2; 0.041; 65%; 15.906; 11 |
| Ship's wheel, TRELLIS (oak): thin spokes | 898 | 106.2; 8.452; 68%; 0.081; 16 | 240.0; 3.742; 63%; 0.167; 13 | 951.2; 0.944; 55%; 0.581; 15 | 3815.8; 0.235; 53%; 2.242; 16 |
| Figurehead, TRELLIS (cream paint) | 806 | 136.1; 5.921; 77%; 0.131; 11 | 304.9; 2.644; 75%; 0.283; 12 | 1224.1; 0.658; 72%; 1.092; 11 | 4891.9; 0.165; 71%; 4.304; 11 |
| Cabriole leg, TRELLIS (walnut), one of four | 300 | 17.6; 17.021; 68%; 0.04; 10 | 39.3; 7.631; 67%; 0.088; 9 | 156.1; 1.922; 68%; 0.354; 9 | 628.2; 0.478; 65%; 1.364; 9 |
| Table top for the legs, kit | 84 | 123.5; 0.68; 20%; 0.3; 8 | 283.5; 0.296; 39%; 1.315; 7 | 1116.8; 0.075; 41%; 5.393; 5 | 4468.8; 0.019; 40%; 21.337; 5 |
| Table on turned legs, kit | 252 | 160.8; 1.568; 68%; 0.432; 6 | 354.8; 0.71; 68%; 0.952; 7 | 1437.8; 0.175; 67%; 3.803; 8 | 5715.5; 0.044; 67%; 15.158; 7 |

## Old against new: the seven TRELLIS pieces, greybox then mesh

Greyboxes (tiers in the piece's profile, the proxy colour) from `evidence/efficiency/carpentry-greybox/`; meshes now. Plan and Room.

| Piece | greybox triangles | mesh triangles | Plan px: greybox, mesh | Plan tri/px: greybox, mesh | Plan earned: greybox, mesh | Room earned px/tri: greybox, mesh | colours at Room: greybox, mesh |
|---|---|---|---|---|---|---|---|
| carp-figurehead | 58 | 806 | 169.8, 136.1 | 0.342, 5.921 | 53%, 77% | 3.263, 0.283 | 9, 12 |
| carp-cabriole-leg | 58 | 300 | 17.6, 17.6 | 3.302, 17.021 | 16%, 68% | 0.245, 0.088 | 8, 9 |
| carp-chair-carved | 34 | 576 | 185.0, 143.0 | 0.184, 4.028 | 5%, 56% | 0.923, 0.314 | 8, 6 |
| carp-capstan | 58 | 428 | 294.5, 137.0 | 0.197, 3.124 | 54%, 79% | 5.92, 0.546 | 8, 10 |
| carp-ships-wheel | 34 | 898 | 210.0, 106.2 | 0.162, 8.452 | 31%, 68% | 4.086, 0.167 | 7, 13 |
| carp-arbor-scroll | 46 | 900 | 909.5, 610.8 | 0.051, 1.474 | 19%, 69% | 10.114, 1.011 | 5, 10 |
| carp-barrel | 34 | 310 | 184.8, 170.2 | 0.184, 1.821 | 34%, 70% | 3.414, 0.853 | 9, 10 |

| Level | piece triangles | Plan tri/px | Plan tri per earned px | Room tri/px | bytes/px at Plan | page memory |
|---|---|---|---|---|---|---|
| with greyboxes | 16,276 | 1.133 | 1.751 | 0.509 | 111.0 | 7.5 MB |
| with the meshes | 21,704 | 1.556 | 2.161 | 0.699 | 157.4 | 10.4 MB |

## Benches

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (48 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Log bench, TRELLIS as made | 484 | 91.0; 5.319; 57%; 0.107; 8 | 205.0; 2.361; 54%; 0.228; 10 | 816.0; 0.593; 56%; 0.943; 10 | 3273.5; 0.148; 54%; 3.644; 7 |
| Log bench, TRELLIS re-mapped to oak | 484 | 129.5; 3.737; 63%; 0.167; 9 | 297.8; 1.626; 59%; 0.364; 10 | 1181.5; 0.41; 60%; 1.453; 7 | 4739.2; 0.102; 59%; 5.781; 6 |
| Bench, kit | 60 | 105.2; 0.57; 64%; 1.119; 10 | 233.6; 0.257; 61%; 2.391; 12 | 944.8; 0.064; 58%; 9.093; 10 | 3781.8; 0.016; 60%; 37.829; 10 |

## The looks: the whole level in each

The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, as the toons are), four views, at that zoom only, 2 triangles a piece.

| Look | held for the wood's look | Plan: tri per earned px, oak to its ramp | Room: tri per earned px, oak to its ramp | Close: tri per earned px, oak to its ramp | Macro: tri per earned px, oak to its ramp |
|---|---|---|---|---|---|
| textured | a 64-texel grain tile per species: 0.15 MB | 2.169; dE 2.3 | 0.987; dE 2.3 | 0.261; dE 2.3 | 0.067; dE 2.3 |
| flat | nothing | 2.161; dE 1.8 | 0.985; dE 1.8 | 0.259; dE 1.8 | 0.066; dE 1.8 |
| grain | nothing (a few uniforms) | 2.161; dE 2.3 | 0.987; dE 2.3 | 0.259; dE 2.3 | 0.065; dE 2.3 |
| sprites (estimated) | one sheet per zoom | 1.08 MB for every kind, 2 triangles a piece | 2.08 MB for every kind, 2 triangles a piece | 6.99 MB for every kind, 2 triangles a piece | 25.43 MB for every kind, 2 triangles a piece |

## Coherence by species (at macro)

| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |
|---|---|---|---|
| oak | 17 | 2.3 | 4.7 (13.2) |
| pine | 6 | 1.6 | 5.3 (20.3) |
| walnut | 7 | 3.1 | 8.1 (32.3) |
| weathered | 10 | 2.8 | 5.0 (12.3) |
| painted | 1 | 3.7 | 0.0 (0.0) |
| painted:cream | 1 | 2.1 | 0.0 (0.0) |
| all | 41 | (best fit oak: 5.4) | 11.2 (26.4) |
| santa (baseline, all wood) | 14 | best fit pine: 11.2 | 11.5 (43.1) |
| pottery (baseline, all wood) | 3 | best fit oak: 10.0 | 4.4 (7.5) |

## The level beside the baselines

| Level | piece triangles | Board tri/px | Plan tri/px | Room tri/px | Close tri/px | Macro tri/px |
|---|---|---|---|---|---|---|
| carpentry | 21,704 | 2.743 | 1.556 | 0.699 | 0.177 | 0.044 |
| santa | 65,106 | 11.297 | 2.827 | 1.257 | 0.314 | 0.079 |
| pottery | 82,043 | 7.986 | 4.49 | 1.993 | 1.122 | 0.125 |
