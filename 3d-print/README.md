# 3D print designs

Target printers: Bambu Lab X2D (AMS Pro + HT) and Bambu Lab P3C (7 tool slots).
Plate: 250 x 250 mm. Parts must fit 238 x 238 (6 mm edge keep-out), Z <= 245. X2D dual-nozzle prints are limited to 235.5 mm in X.

## Workflow
`python3 designs/<name>.py` builds every part, validates it, and writes `output/<name>/stl/*.stl` plus coloured 3MF plate files (`<name>_plateNofM.3mf`), shelf-packed onto 250 mm plates, new plate when full.
Validation (lib/printkit.py): watertight, consistent winding, positive volume, single body, sits on z=0, fits build volume, >=50 mm2 bed contact.

## Rules baked in
- Units mm, each part oriented flat-side-down, no supports needed.
- Splits: anything over the build volume, or needing supports, is split into parts joined by pegs/sockets with 0.2 mm/side clearance.
- Use 3MF for colour; STL carries geometry only. Not yet test-loaded in Bambu Studio -- check colours/scale on import.

## Designs
- `lopsided_mischief_tree` - original 5-part tabletop tree (base, 3 tiers, star), ~121 mm tall, 10 mm round pegs. Print with 0.2 mm layers, 15% infill, 3 walls.
