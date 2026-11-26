# Small disk-spacer assembly stagger study

This geometry-only study represents a modest assembly error in the canonical
three-gap RPC. There is one 2 mm disk spacer in each gap. The middle disk stays
at the nominal lateral center, while the two outer-gap disks are displaced in
opposite directions by 25% of the disk diameter:

```text
gap 3:  +0.50 mm
gap 2:   0.00 mm
gap 1:  -0.50 mm
```

The reference point has all three disk centers at `0.00 mm` relative to the
detector center. This interpretation models two misplaced disks rather than two
disks per gap.

No solver or physical-model variant is introduced. The implementation uses the
existing `geometry.spacer_center_offsets_mm_by_gap` input and the canonical
WORLD builder and temporal simulation facade. The aligned and assembly-error
points share detector dimensions, materials, incident rate, deposited-charge
closure, mesh nodes and numerical policy.

Run the default 300 s `lowR_hi` comparison with:

```bash
.venv/bin/python scripts/studies/compare_small_disk_assembly_stagger.py
```

The offset fraction can be changed without code edits:

```bash
.venv/bin/python scripts/studies/compare_small_disk_assembly_stagger.py \
  --offset-fraction 0.10
```

Results and provenance are written under:

```text
results/small_disk_assembly_stagger_study/manual/
```

The earlier study outputs are archived at
`legacy/PAST_ARTIFACTS/small_disk_assembly_stagger_study/`.

The saved outputs include the geometry comparison, canonical raw point stores,
the final potential maps, a spacer-centered potential-difference map, effective
gap-field profiles, a CSV summary and machine-readable metadata.
