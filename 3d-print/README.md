# 3D print designs

Target printers: Bambu Lab X2D (AMS Pro + HT) and Bambu Lab P3C (7 tool slots).
Safe common build envelope used for every part: 225 x 245 x 245 mm (below both printers' limits, leaving room for purge/skirt).

## Workflow
`python3 designs/<name>.py` builds every part, validates it, and writes `output/<name>/stl/*.stl` plus a coloured `<name>.3mf`.
Validation (lib/printkit.py): watertight, consistent winding, positive volume, single body, sits on z=0, fits build volume, >=50 mm2 bed contact.

## Rules baked in
- Units mm, each part oriented flat-side-down, no supports needed.
- Splits: anything over the build volume, or needing supports, is split into parts joined by pegs/sockets with 0.2 mm/side clearance.
- Use 3MF for colour; STL carries geometry only. Not yet test-loaded in Bambu Studio -- check colours/scale on import.

## Designs
- `lopsided_mischief_tree` - original 5-part tabletop tree (base, 3 tiers, star), ~121 mm tall, 10 mm round pegs. Print with 0.2 mm layers, 15% infill, 3 walls.
