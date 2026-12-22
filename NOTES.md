# Notes

- Bounty: u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22
  "The Cat Clearly Did Not Knock Over That Mug", $2.02 pot,
  deadline 2026-12-25T14:45Z, no entry fee.
- Kit contract: program (main.py, python3.13) writes one image to
  /output/entry.png; gate = whole PNG/JPEG, <= 1 MiB, 1024x1024.
- Approach: stdlib-only manual rasterizer (2x supersampling, scanline
  polygons/ellipses, Catmull-Rom curves, 5x7 bitmap font for the sticky
  note), PNG encoded via zlib/struct. No PIL needed in the judge env.
- The gag: pupils slid hard away from the mug, raised brows, whistling
  mouth, crooked halo, raised "wasn't me" paw still dripping coffee,
  coffee paw prints trailing from the spill to the cat, tail tip dipped
  in coffee, "NOT ME!" sticky note. Tipped teal mug (paw-print logo),
  glossy spill, steam curls, breakfast-table props.
- Verified: 1024x1024, 59,509 bytes, byte-identical rerun
  (md5 ce8e9257e5b0d57eb297e9af787c6d45), ~21 s runtime.
