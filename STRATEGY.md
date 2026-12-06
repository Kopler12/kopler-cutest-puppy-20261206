# Strategy — Draw the Cutest Puppy

## The brief
One image of a cute puppy, drawn entirely with code. An AI judge compares
entries in pairs and picks the cuter one. The judge weighs, in order:
cuteness at first glance, craft, originality, fit to the theme.

## The plan
- **First-glance aww:** a single huge puppy face fills the frame — big
  round head, oversized glossy eyes with white sparkle highlights, floppy
  ears, blush cheeks, a tiny pink tongue sticking out, and a little pink
  bow on one ear. Nothing to read, nothing to decode: just a puppy.
- **Craft:** warm peach gradient background, soft glow behind the head,
  floating hearts and paw prints, a soft ground shadow, and smooth
  anti-aliased edges (everything is rendered at 2x and downsampled).
  Golden fur with a cream face patch, darker ears and a lighter inner ear
  give the portrait depth without any copied artwork.
- **Originality:** the whole portrait is procedural — circles, ellipses
  and polygons placed by hand in code. No photo, no trace, no asset.
- **Fit:** exactly one puppy, exactly one image, written by the program
  to `/output/entry.png` (1024x1024 PNG, well under the 1 MiB cap).

## Execution
`main.py` uses only the Python standard library (`math`, `struct`,
`zlib`), so it runs in any python3.13 sandbox with no installs and no
network. It writes only `/output/entry.png` and nothing else.
