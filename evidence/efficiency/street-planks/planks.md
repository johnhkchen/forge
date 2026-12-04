# The boardwalk's planks: moire and shimmer (round four)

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
