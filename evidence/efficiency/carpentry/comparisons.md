# The carpentry studio, measured

From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views.

## One workbench, five ways

The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| TRELLIS, as made | 1,298 | 260.8; 4.978; 71%; 0.143; 10 | 585.0; 2.219; 68%; 0.307; 9 | 1037.8; 1.251; 67%; 0.536; 7 | 9371.5; 0.139; 64%; 4.626; 6 |
| TRELLIS, re-mapped to oak | 1,298 | 264.8; 4.903; 70%; 0.143; 12 | 591.0; 2.196; 66%; 0.301; 10 | 1050.8; 1.235; 65%; 0.525; 9 | 9483.5; 0.137; 63%; 4.606; 9 |
| Kit, flat blocks | 192 | 304.5; 0.631; 65%; 1.028; 10 | 697.8; 0.275; 62%; 2.259; 9 | 1242.2; 0.155; 61%; 3.923; 9 | 11102.5; 0.017; 58%; 33.659; 7 |
| Kit, pixel grain | 192 | 290.8; 0.66; 67%; 1.019; 9 | 660.5; 0.291; 67%; 2.312; 11 | 1186.0; 0.162; 65%; 4.04; 8 | 10602.2; 0.018; 62%; 34.402; 8 |
| Kit, textured | 192 | 342.8; 0.56; 80%; 1.423; 9 | 775.5; 0.248; 76%; 3.065; 10 | 1384.8; 0.139; 71%; 5.098; 10 | 12293.8; 0.016; 73%; 46.478; 9 |

## Lattice three ways

Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 354.0; 3.232; 90%; 0.278; 12 | 793.5; 1.442; 90%; 0.626; 12 | 1409.5; 0.812; 90%; 1.111; 11 | 12715.0; 0.09; 90%; 9.987; 11 |
| Arbor, thin boxes | 652 | 467.5; 1.395; 90%; 0.647; 5 | 1035.8; 0.629; 86%; 1.362; 10 | 1891.5; 0.345; 83%; 2.415; 11 | 17103.0; 0.038; 78%; 20.328; 13 |
| Arbor, pixel card | 272 | 446.5; 0.609; 87%; 1.43; 8 | 939.0; 0.29; 88%; 3.053; 9 | 1535.0; 0.177; 86%; 4.854; 14 | 13790.2; 0.02; 79%; 40.116; 14 |
| Arbor, decal | 276 | 570.0; 0.484; 88%; 1.812; 12 | 1268.2; 0.218; 86%; 3.973; 13 | 2298.5; 0.12; 84%; 7.04; 13 | 20756.8; 0.013; 81%; 60.948; 10 |
| Trellis panel, pixel card | 50 | 217.5; 0.23; 76%; 3.284; 7 | 414.8; 0.121; 83%; 6.911; 7 | 664.5; 0.075; 82%; 10.903; 9 | 5660.8; 0.009; 78%; 88.784; 11 |
| Rope net, thin boxes | 312 | 277.5; 1.124; 88%; 0.78; 10 | 632.8; 0.493; 89%; 1.8; 9 | 1110.2; 0.281; 83%; 2.948; 9 | 9990.5; 0.031; 82%; 26.338; 13 |
| Rope net, pixel card | 26 | 383.0; 0.068; 90%; 13.223; 6 | 692.5; 0.038; 88%; 23.529; 8 | 1061.5; 0.024; 88%; 35.731; 11 | 8015.5; 0.003; 86%; 266.592; 10 |
| Rope net, decal | 28 | 624.2; 0.045; 56%; 12.459; 7 | 1397.0; 0.02; 64%; 32.016; 6 | 2494.0; 0.011; 63%; 55.76; 4 | 22368.5; 0.001; 38%; 307.54; 6 |

## Turned and hybrid

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Barrel, lathe | 176 | 119.3; 1.475; 60%; 0.407; 12 | 268.0; 0.657; 58%; 0.879; 14 | 473.8; 0.371; 59%; 1.595; 11 | 4279.1; 0.041; 55%; 13.362; 11 |
| Capstan, lathe | 200 | 184.2; 1.085; 93%; 0.855; 14 | 404.0; 0.495; 94%; 1.906; 15 | 711.2; 0.281; 95%; 3.371; 15 | 6462.0; 0.031; 92%; 29.566; 13 |
| Spindle, lathe | 140 | 14.0; 10.0; 39%; 0.039; 4 | 31.2; 4.48; 55%; 0.124; 5 | 50.2; 2.786; 67%; 0.24; 8 | 457.0; 0.306; 56%; 1.846; 7 |
| Table on turned legs | 492 | 153.2; 3.21; 73%; 0.227; 6 | 353.2; 1.393; 70%; 0.505; 8 | 634.8; 0.775; 67%; 0.865; 9 | 5687.2; 0.087; 66%; 7.691; 9 |
| Table top (TRELLIS legs to come) | 84 | 123.2; 0.682; 20%; 0.301; 6 | 284.5; 0.295; 42%; 1.414; 6 | 502.0; 0.167; 40%; 2.361; 7 | 4476.5; 0.019; 40%; 21.182; 5 |
| Chair, kit | 120 | 57.6; 2.082; 86%; 0.412; 10 | 132.9; 0.903; 82%; 0.912; 10 | 237.9; 0.504; 84%; 1.66; 10 | 2121.2; 0.057; 81%; 14.326; 14 |
| Boat on stocks, kit | 500 | 676.5; 0.739; 67%; 0.904; 11 | 1545.0; 0.324; 68%; 2.104; 12 | 2756.2; 0.181; 66%; 3.652; 13 | 24771.5; 0.02; 66%; 32.748; 11 |
| Lumber rack, kit | 432 | 595.2; 0.726; 73%; 1.008; 16 | 1345.0; 0.321; 75%; 2.34; 11 | 2418.5; 0.179; 73%; 4.098; 13 | 21565.2; 0.02; 76%; 37.71; 12 |
| Tool wall, kit | 212 | 129.5; 1.637; 22%; 0.136; 6 | 288.8; 0.734; 28%; 0.383; 6 | 519.5; 0.408; 28%; 0.697; 6 | 4665.5; 0.045; 28%; 6.228; 5 |
| Lathe, kit | 260 | 200.5; 1.297; 75%; 0.578; 10 | 462.5; 0.562; 66%; 1.178; 11 | 815.2; 0.319; 70%; 2.187; 10 | 7328.5; 0.035; 63%; 17.836; 11 |

## Benches

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Log bench, TRELLIS as made | 484 | 92.5; 5.232; 57%; 0.108; 9 | 208.0; 2.327; 56%; 0.243; 10 | 367.8; 1.316; 57%; 0.436; 9 | 3325.5; 0.146; 56%; 3.833; 7 |
| Log bench, TRELLIS re-mapped to oak | 484 | 136.5; 3.546; 62%; 0.174; 10 | 306.2; 1.58; 62%; 0.391; 7 | 549.2; 0.881; 61%; 0.688; 6 | 4935.8; 0.098; 59%; 6.031; 7 |
| Bench, kit | 60 | 111.6; 0.538; 59%; 1.101; 10 | 250.6; 0.239; 57%; 2.401; 12 | 450.1; 0.133; 54%; 4.076; 13 | 4046.2; 0.015; 50%; 33.651; 9 |

## The looks: the whole level in each

The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, as the toons are), four views, at that zoom only, 2 triangles a piece.

| Look | held for the wood's look | Plan: tri per earned px, oak to its ramp | Room: tri per earned px, oak to its ramp | Close: tri per earned px, oak to its ramp | Macro: tri per earned px, oak to its ramp |
|---|---|---|---|---|---|
| textured | a 64-texel grain tile per species: 0.15 MB | 1.81; dE 2.3 | 0.82; dE 2.3 | 0.471; dE 2.3 | 0.055; dE 2.3 |
| flat | nothing | 1.819; dE 2.3 | 0.832; dE 2.3 | 0.475; dE 2.3 | 0.056; dE 2.3 |
| grain | nothing (a few uniforms) | 1.819; dE 2.3 | 0.824; dE 2.3 | 0.475; dE 2.3 | 0.055; dE 2.3 |
| sprites (estimated) | one sheet per zoom | 1.06 MB for every kind, 2 triangles a piece | 2.05 MB for every kind, 2 triangles a piece | 3.33 MB for every kind, 2 triangles a piece | 24.95 MB for every kind, 2 triangles a piece |

## Coherence by species (at macro)

| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |
|---|---|---|---|
| oak | 14 | 2.3 | 6.3 (25.3) |
| pine | 6 | 1.6 | 3.8 (10.9) |
| walnut | 5 | 1.3 | 11.4 (32.3) |
| weathered | 9 | 2.8 | 6.4 (18.7) |
| painted | 1 | 3.7 | 0.0 (0.0) |
| all | 34 | (best fit oak: 4.9) | 11.5 (34.0) |
| santa (baseline, all wood) | 14 | best fit pine: 11.2 | 11.5 (43.1) |
| pottery (baseline, all wood) | 3 | best fit oak: 10.0 | 4.4 (7.5) |

## The level beside the baselines

| Level | piece triangles | Board tri/px | Plan tri/px | Room tri/px | Close tri/px | Macro tri/px |
|---|---|---|---|---|---|---|
| carpentry | 16,668 | 2.088 | 1.183 | 0.532 | 0.3 | 0.033 |
| santa | 65,106 | 11.297 | 2.827 | 1.257 | 0.314 | 0.079 |
| pottery | 82,043 | 7.986 | 4.49 | 1.993 | 1.122 | 0.125 |
