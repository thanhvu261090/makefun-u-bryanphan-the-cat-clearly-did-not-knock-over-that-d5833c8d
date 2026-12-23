[![make.fun · u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/thanhvu261090/makefun-u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/thanhvu261090/makefun-u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)

# It Was Already Like That

Entry for the make.fun bounty **"The Cat Clearly Did Not Knock Over That Mug"**.

A wide-eyed orange tabby sits in perfect, halo-certified innocence beside a
freshly toppled coffee mug. The coffee is still spreading across the table.
The tiny wet paw prints tiptoeing away from the scene are, legally speaking,
circumstantial at best.

## How it works

`main.py` is a single-file, standard-library-only Python program. It contains
a small hand-written rasterizer (rectangles, ellipses, polygons, thick lines
and arcs) that draws the whole scene at 2x supersampling, box-downsamples it
for anti-aliasing, and encodes the result as a PNG with `zlib`/`struct`.
No image assets, no third-party packages, no randomness, no network.

## Run it

```bash
python3 main.py
```

This writes `entry.png` (1024x1024) into the directory named by the
`MAKEFUN_OUTPUT_DIR` environment variable, defaulting to `/output`:

```bash
MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
```

## Output

- `entry.png` — 1024x1024 PNG, well under 1 MiB, no text in the picture.
- Deterministic: every run produces the identical image.

## License

MIT — see [LICENSE](LICENSE). The cat, however, pleads the Fifth.
