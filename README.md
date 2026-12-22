# The Cat Clearly Did Not Knock Over That Mug

[![make.fun bounty](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/zalana28/cat-mug-entry/rank.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/zalana28/cat-mug-entry/reward.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry)

Entry for the make.fun bounty [The Cat Clearly Did Not Knock Over That Mug](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-entry).

One square picture: a house cat sitting calmly beside a freshly knocked-over
coffee mug, wearing its most convincing innocent face — pupils slid as far
from the mug as they will go, a crooked halo, one paw raised in a "wasn't me"
shrug (still dripping), and a trail of coffee paw prints leading straight
back to the cat. A sticky note on the wall records the official alibi:
NOT ME!

## How to run

Python 3, standard library only — no dependencies.

```sh
python3 main.py
```

Writes a 1024×1024 PNG to `/output/entry.png` (falling back to
`./output/entry.png` when `/output` is not writable). The picture is
rasterized from scratch at 2× supersampling by a small painter in
`main.py` (ellipses, scanline polygons, Catmull-Rom curves, a 5×7 bitmap
font) and encoded as PNG with `zlib`. Output is deterministic:
byte-identical on every run.

## License

MIT — see [LICENSE](LICENSE).
