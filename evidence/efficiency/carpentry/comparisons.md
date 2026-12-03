# The carpentry studio, measured

From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views.

## One workbench, five ways

The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| TRELLIS, as made | 1,298 | 258.8; 5.016; 73%; 0.145; 9 | 579.2; 2.241; 68%; 0.306; 7 | 1036.5; 1.252; 67%; 0.533; 7 | 9335.5; 0.139; 64%; 4.606; 6 |
| TRELLIS, re-mapped to oak | 1,298 | 261.8; 4.959; 70%; 0.141; 12 | 581.8; 2.231; 66%; 0.296; 10 | 1045.0; 1.242; 65%; 0.524; 10 | 9414.8; 0.138; 63%; 4.567; 10 |
| Kit, flat blocks | 192 | 300.2; 0.639; 67%; 1.044; 10 | 693.2; 0.277; 64%; 2.33; 9 | 1231.0; 0.156; 60%; 3.823; 8 | 11006.8; 0.017; 58%; 33.144; 7 |
| Kit, pixel grain | 192 | 286.0; 0.671; 70%; 1.039; 8 | 634.5; 0.303; 67%; 2.211; 11 | 1143.8; 0.168; 63%; 3.761; 8 | 10279.0; 0.019; 62%; 33.02; 9 |
| Kit, textured | 192 | 328.0; 0.585; 74%; 1.266; 8 | 752.8; 0.255; 69%; 2.697; 9 | 1355.0; 0.142; 67%; 4.711; 9 | 12099.2; 0.016; 64%; 40.5; 6 |

## Lattice three ways

Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 386.5; 2.96; 90%; 0.305; 11 | 863.0; 1.326; 91%; 0.684; 11 | 1534.5; 0.746; 90%; 1.205; 11 | 13833.8; 0.083; 89%; 10.799; 11 |
| Arbor, thin boxes | 652 | 507.0; 1.286; 91%; 0.704; 6 | 1176.2; 0.554; 84%; 1.522; 11 | 2116.8; 0.308; 84%; 2.714; 14 | 18907.5; 0.034; 78%; 22.564; 13 |
| Arbor, pixel card | 272 | 456.2; 0.596; 88%; 1.484; 6 | 1048.0; 0.26; 86%; 3.332; 13 | 1706.0; 0.159; 86%; 5.392; 13 | 15083.5; 0.018; 80%; 44.288; 14 |
| Arbor, decal | 276 | 662.0; 0.417; 85%; 2.04; 12 | 1431.0; 0.193; 84%; 4.368; 13 | 2561.5; 0.108; 84%; 7.823; 14 | 23074.2; 0.012; 80%; 66.774; 10 |
| Trellis panel, pixel card | 50 | 285.0; 0.175; 70%; 4.004; 8 | 468.8; 0.107; 85%; 7.993; 7 | 803.8; 0.062; 84%; 13.522; 8 | 6195.0; 0.008; 80%; 99.146; 11 |
| Rope net, thin boxes | 312 | 277.5; 1.124; 88%; 0.78; 10 | 632.8; 0.493; 89%; 1.8; 9 | 1110.2; 0.281; 83%; 2.948; 9 | 9990.5; 0.031; 82%; 26.338; 13 |
| Rope net, pixel card | 26 | 383.0; 0.068; 90%; 13.223; 6 | 692.5; 0.038; 88%; 23.518; 8 | 1061.5; 0.024; 88%; 35.706; 11 | 8015.5; 0.003; 86%; 266.209; 10 |
| Rope net, decal | 28 | 624.2; 0.045; 56%; 12.487; 7 | 1397.0; 0.02; 64%; 32.08; 6 | 2494.0; 0.011; 63%; 55.847; 4 | 22368.5; 0.001; 38%; 307.739; 6 |

## Turned and hybrid

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Barrel, lathe | 176 | 119.8; 1.469; 59%; 0.404; 12 | 270.0; 0.652; 60%; 0.923; 14 | 478.5; 0.368; 60%; 1.628; 11 | 4312.0; 0.041; 55%; 13.472; 10 |
| Capstan, lathe | 200 | 182.5; 1.096; 93%; 0.846; 14 | 402.8; 0.497; 94%; 1.888; 15 | 714.4; 0.28; 95%; 3.378; 15 | 6430.9; 0.031; 92%; 29.621; 13 |
| Spindle, lathe | 68 | 13.8; 4.945; 41%; 0.083; 5 | 31.2; 2.176; 23%; 0.104; 6 | 49.8; 1.367; 65%; 0.478; 8 | 449.8; 0.151; 62%; 4.092; 6 |
| Table on turned legs | 252 | 159.5; 1.58; 71%; 0.45; 6 | 352.8; 0.714; 68%; 0.954; 7 | 634.0; 0.397; 69%; 1.732; 8 | 5694.8; 0.044; 67%; 15.051; 8 |
| Table top (TRELLIS legs to come) | 84 | 123.2; 0.682; 20%; 0.287; 6 | 283.8; 0.296; 41%; 1.381; 6 | 502.0; 0.167; 39%; 2.315; 6 | 4475.5; 0.019; 40%; 21.304; 5 |
| Chair, kit | 120 | 59.6; 2.013; 80%; 0.396; 10 | 132.1; 0.908; 83%; 0.918; 10 | 232.4; 0.516; 85%; 1.655; 11 | 2101.9; 0.057; 81%; 14.125; 14 |
| Boat on stocks, kit | 500 | 676.5; 0.739; 67%; 0.904; 11 | 1545.0; 0.324; 68%; 2.104; 12 | 2756.2; 0.181; 66%; 3.652; 13 | 24771.5; 0.02; 66%; 32.748; 11 |
| Lumber rack, kit | 432 | 595.2; 0.726; 73%; 1.008; 16 | 1345.0; 0.321; 75%; 2.34; 11 | 2418.5; 0.179; 73%; 4.098; 13 | 21565.2; 0.02; 76%; 37.71; 12 |
| Tool wall, kit | 212 | 129.5; 1.637; 22%; 0.136; 6 | 288.8; 0.734; 28%; 0.383; 6 | 519.5; 0.408; 28%; 0.697; 6 | 4665.5; 0.045; 28%; 6.228; 5 |
| Lathe, kit | 180 | 200.2; 0.899; 75%; 0.836; 11 | 462.2; 0.389; 66%; 1.701; 11 | 815.2; 0.221; 70%; 3.159; 12 | 7322.2; 0.025; 63%; 25.739; 11 |

## Benches

| Piece | triangles | Plan (16 px/m): px, tri/px, earned, earned px/tri, colours | Room (24 px/m): px, tri/px, earned, earned px/tri, colours | Close (32 px/m): px, tri/px, earned, earned px/tri, colours | Macro (96 px/m): px, tri/px, earned, earned px/tri, colours |
|---|---|---|---|---|---|
| Log bench, TRELLIS as made | 484 | 91.0; 5.319; 57%; 0.107; 8 | 205.0; 2.361; 54%; 0.228; 10 | 363.8; 1.331; 56%; 0.423; 10 | 3272.8; 0.148; 54%; 3.643; 7 |
| Log bench, TRELLIS re-mapped to oak | 484 | 129.5; 3.737; 63%; 0.167; 9 | 297.8; 1.626; 59%; 0.364; 10 | 529.5; 0.914; 60%; 0.656; 7 | 4739.2; 0.102; 59%; 5.781; 6 |
| Bench, kit | 60 | 105.2; 0.57; 55%; 0.959; 9 | 233.6; 0.257; 56%; 2.179; 9 | 419.6; 0.143; 53%; 3.689; 13 | 3781.8; 0.016; 52%; 32.451; 9 |

## The looks: the whole level in each

The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, as the toons are), four views, at that zoom only, 2 triangles a piece.

| Look | held for the wood's look | Plan: tri per earned px, oak to its ramp | Room: tri per earned px, oak to its ramp | Close: tri per earned px, oak to its ramp | Macro: tri per earned px, oak to its ramp |
|---|---|---|---|---|---|
| textured | a 64-texel grain tile per species: 0.15 MB | 1.731; dE 2.3 | 0.783; dE 2.3 | 0.449; dE 2.3 | 0.053; dE 2.3 |
| flat | nothing | 1.751; dE 2.3 | 0.794; dE 2.3 | 0.452; dE 2.3 | 0.053; dE 2.3 |
| grain | nothing (a few uniforms) | 1.751; dE 2.3 | 0.788; dE 2.3 | 0.453; dE 2.3 | 0.053; dE 2.3 |
| sprites (estimated) | one sheet per zoom | 1.06 MB for every kind, 2 triangles a piece | 2.06 MB for every kind, 2 triangles a piece | 3.35 MB for every kind, 2 triangles a piece | 25.07 MB for every kind, 2 triangles a piece |

## Coherence by species (at macro)

| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |
|---|---|---|---|
| oak | 14 | 2.3 | 5.7 (25.3) |
| pine | 6 | 1.6 | 3.8 (10.9) |
| walnut | 5 | 1.3 | 11.4 (32.3) |
| weathered | 9 | 2.8 | 6.4 (18.7) |
| painted | 1 | 3.7 | 0.0 (0.0) |
| all | 34 | (best fit oak: 4.9) | 11.3 (34.0) |
| santa (baseline, all wood) | 14 | best fit pine: 11.2 | 11.5 (43.1) |
| pottery (baseline, all wood) | 3 | best fit oak: 10.0 | 4.4 (7.5) |

## The level beside the baselines

| Level | piece triangles | Board tri/px | Plan tri/px | Room tri/px | Close tri/px | Macro tri/px |
|---|---|---|---|---|---|---|
| carpentry | 16,276 | 1.999 | 1.133 | 0.509 | 0.287 | 0.032 |
| santa | 65,106 | 11.297 | 2.827 | 1.257 | 0.314 | 0.079 |
| pottery | 82,043 | 7.986 | 4.49 | 1.993 | 1.122 | 0.125 |
