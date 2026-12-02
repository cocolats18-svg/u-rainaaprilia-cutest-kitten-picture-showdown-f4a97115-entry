# Cutest Kitten Picture Showdown — make.fun entry

[![make.fun](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/cocolats18-svg/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115-entry/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/cocolats18-svg/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115-entry/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

Entry for the [Cutest Kitten Picture Showdown](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
competition on [make.fun](https://make.fun).

## The picture

A tiny cream-and-ginger kitten, curled up asleep in a sunlit woven basket in
warm golden-hour light. Big soft amber eyes, half-closed and sleepy-happy,
pink nose, whiskers, blushing cheeks, and two little paws draped over the
basket's rim. A small orange butterfly hovers beside the kitten's ear, and a
little paper heart is pinned to the front of the basket. No text in the image.

## How the program works

`main.py` is a single self-contained Python program using **only the standard
library** (`math`, `os`, `random`, `struct`, `zlib`) — no Pillow, no network,
no files read at runtime.

- It builds the picture pixel by pixel in an 800×800 framebuffer with its own
  tiny rasterizer: soft-edged ellipses and circles, scanline polygon fills,
  Bresenham lines, elliptical arcs, and deterministic seeded speckling for fur
  texture.
- The scene is drawn back to front: warm gradient sky with sun glow and soft
  bokeh, basket, curled body, head with ears and ginger cap, big half-closed
  eyes with sparkles, muzzle, whiskers, paws over the rim, paper heart,
  butterfly, and a gentle vignette.
- It encodes the framebuffer as a PNG itself (IHDR/IDAT/IEND chunks, zlib
  compression, CRCs) and writes it to `$MAKEFUN_OUTPUT_DIR/entry.png`
  (default `/output/entry.png`).

Run it with:

```sh
python3 -P -s main.py
```

It finishes in about 2–3 seconds and writes an 800×800 PNG of roughly
127 KB — well inside the competition's 1 MiB / 1024×1024 limits.

## License

MIT — see [LICENSE](LICENSE).
