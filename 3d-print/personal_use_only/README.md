# PERSONAL USE ONLY - do not sell, list, or post these files online
Mash-ups of third-party characters, made for the owner's own family. Geometry is original (no official models used).
Anything for sale lives in `../designs/` instead.

## green_hedgehog_santa
Green hedgehog, Grinch-style smirk, Santa hat, red shoes, white mittens. 5 colours, 128.5 mm tall, 80 mm round base, no supports needed.
Colour parts tile with ZERO overlap (checked). STL parts in `stl_assembled_frame/` share one coordinate frame:
import all five together in Bambu Studio and answer YES to "load as a single object with multiple parts", then assign filaments:
black = pupils_nose_mouth, white = white_eyes_gloves_trim_base, cream = cream_muzzle_belly, red = red_hat_shoes, green = green_body_head_quills.
Not yet test-loaded in Bambu Studio.

## green_hedgehog_runner  (kit version - supersedes the single-piece figure above)
Running pose on a rocky base, ~172 mm tall, 132 x 135 mm base. 20 print pieces, 2 plates. PERSONAL USE ONLY.
Colours: green, cream, white, red, black, yellow, grey (base) + dark grey (shards).

### Print rules baked in
- Big organic pieces are split in half on a flat plane and printed flat-side-down (no supports). Quills print standing on flat roots.
- Peg/socket joints with 0.2 mm/side clearance (confirm with `output/fit_coupon` first). Sockets are <=10.4 mm wide so they bridge.
- Checks run on every build: watertight, true-surface overhang >45 deg, colours tile with no overlap, no piece-to-piece clashes,
  halves add back to the whole piece, 3MF reloaded and checked inside the plate (usable 228 mm: fits X2D dual-nozzle too).

### Assembly order
1. Glue each pair of halves (torso, head, hat, both legs, both arms) with CA glue / plastic cement; clamp until set.
2. Peg legs into the torso hip sockets; peg arms into the shoulder sockets; peg head into the neck.
3. Glue the front shoe peg into the base socket (front foot = the planted one).
4. Push the 5 quills onto the pegs on the back of the head; set the hat on top (it self-locates on the crown).
5. Sand any tight peg lightly before glue. Test-fit everything dry first.

### Not verified (needs a human in Bambu Studio)
Colour/filament mapping from the 3MF, real peg clearance, bridging of the socket arches. STL files for every colour body are in `stl/`.
Rough filament: 145-207 g (estimate), plus purge.
