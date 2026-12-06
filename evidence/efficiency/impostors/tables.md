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
