# One Image: A Friendly Robot Trying to Bake Bread

![make.fun competition](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)
![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/jinan86/robot-bake-bread-dec17/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/jinan86/robot-bake-bread-dec17/reward.svg)

Entry for the competition [One Image: A Friendly Robot Trying to Bake Bread](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) on make.fun: one square 1024x1024 picture of a tiny, earnest kitchen robot dusted in flour, proudly holding a hilariously lopsided loaf of sourdough bread.

The scene: a small teal robot with a big round head, tilted chef hat, wobbling antenna ball, glossy eyes glancing proudly (and a little anxiously) at its work, blush cheeks and a proud open smile. It holds the loaf up like a trophy — the golden, diagonally scored sourdough is far bigger than its head, swollen on one side and tapering on the other, tilting heavily while one little foot lifts to balance the load. Flour dusts the hat, shell, apron and shoes, hangs in the air, and spills across the wooden floor of a warm morning kitchen with an arched window and shelves of jars.

## Approach

Pure Python standard library, single file `main.py`, no dependencies and no network. The picture is drawn procedurally: shapes (ellipses, capsules, rounded rectangles, polylines, polygons) are rasterised with signed-distance anti-aliasing and soft edges, layered back to front with vertical gradients, highlights and soft shadows, so edges stay smooth like an illustration rather than pixel art. The PNG is encoded by hand with `zlib` and `struct`. Nothing is random, so two runs write byte-identical output (1024x1024, about 399 KB, well under the 1 MiB gate).

## Running

The grader runs `python3 main.py`; the program writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).

Local check:

```sh
mkdir -p out
MAKEFUN_OUTPUT_DIR=out python3 main.py
ls -l out/entry.png
```

## License

MIT
