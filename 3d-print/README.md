# 3D print designs

Printers: Bambu Lab X2D (AMS Pro + HT) and Bambu Lab P3C (7 tool slots). Plate: 250 x 250 mm.
Parts must fit 238 x 238 mm (6 mm edge keep-out), Z <= 245. X2D dual-nozzle prints are limited to 235.5 mm in X.

## Workflow (checks run BEFORE and AFTER every build)
`python3 designs/<name>.py` builds, validates, audits, and exports. Output: `output/<name>/stl/*.stl` and coloured 3MF plate files
(`<name>_plateNofM.3mf`, shelf-packed, new plate when full). The script ends with `ALL CHECKS PASSED` or `CHECKS FAILED - DO NOT PRINT`.

Build checks (lib/printkit.py): watertight, consistent winding, positive volume, single body, on z=0, fits plate, >=50 mm2 bed contact.
Audit (lib/audit.py): overhangs >45 deg (must be ~0 so no supports), features thinner than 0.8 mm, assembled-position interference between parts,
3MF re-loaded and checked for inside-plate position.

## Still NOT verified (needs a human in Bambu Studio)
Colours/filament mapping on import, scale, and real-world fit. Print `output/fit_coupon` (about 4 g) first to confirm clearance.

## Designs
- `lopsided_mischief_tree` - original 5-part tabletop tree (base, 3 tiers, star), **167 mm tall** assembled, 10 mm pegs into 10.4 mm sockets
  (0.2 mm/side). No supports. Star tips are slightly thinner than 0.8 mm and will print slightly rounded.
- `fit_coupon` - 5 sockets at 0.10-0.30 mm clearance plus one peg.
