# Changelog

All official releases follow [Semantic Versioning 2.0.0](https://semver.org/). The authoritative released revision is the immutable Git tag; scientific provenance is recorded independently in the result manifests.

## 0.5.0 (proposed, unreleased)

Modular microphysics and conservative deposition architecture. Feature freeze established after RPC-225; [release gates](docs/release/V050_CONVERGENCE.md) remain pending until final acceptance.

### Added and changed

- Unified DOMAIN-scoped numerical input, actual operation and ordinary/split state snapshots, SI coordinate access and native gap descriptors for supported 2D and 3D models.
- Physical absolute-field charge response and derivatives, with separation of per-event response, profiles, physical K and irradiation. Retired normalized-field charge laws, including compatibility adapters.
- Signed species-aware planar kernels, independent source and receiver overlaps, conservative event/current transfer and exact Dirac descriptor reassembly.
- Explicit matched full, structured and direct native deposition evaluations, multigap and supported binary/fractional 2D and disk 3D support, including focused current/Jacobian/trajectory comparisons. These do not imply arbitrary geometry coverage or a new production runtime mode.
- Explicit single-gap external finite-cell and descriptor-aware Dirac output for fractional disk geometries, plus restricted offline tabulated curved endpoint integration. General curved finite-spread integration, spacer-side transport and external implicit derivatives remain unsupported.
- Polygon WORLD rasterization and critical mesh roundoff corrections; local-first bounded verification with hosted cross-version and distribution release gates.

### Compatibility

- Incompatible pre-1.0 change: configurations using the former rate_loading.deposited_charge_model = "tabulated" and normalized E/E0 knots must use a reviewed physical-field table with model "tabulated_absolute_field", E_abs_V_m (V/m) and q_pC. Choose a physically justified absolute field calibration; no implicit normalization or reinterpretation of measured tables. Physical derivative API fields now use derivatives with respect to actual field magnitude, not normalized field.
- Existing named proposals, physical/computational setups, empirical closure CSVs, Make/CLI and GUI files are unchanged versus v0.4.0; resolved-plan equivalence and final integration checks remain required. New developer interfaces are scoped; no generic external interchange format or automatic implicit integration is promised.
- Historical stores retain their producing revision and digest. Use compatible source for strict analysis or resume. Example 01 must be genuinely regenerated under final 0.5.0 package metadata; do not rewrite old provenance.

### Verification and limitations

- [RPC-227](docs/audit/reports/RPC-227-execution.md): independently certified frozen input digest, 1,295 passes, one known strict Example 01 reference digest failure, five warnings. This is a pre-version diagnostic checkpoint, not final release acceptance. [RPC-228](docs/audit/reports/RPC-228-execution.md) genuinely regenerated Example 01 under version 0.5.0; exact producing revision `e110d13dd5cb80e5c2ac69d73ce4bd1333992079`, simulation-input digest `6ca925c1df807e7a3758d6186887079d731f81790687edd7c01265bed2839bcd`. All previously approved numerical comparison bounds passed, including maximum history-potential difference 4.239e-10 V, central-field difference 4.245e-13 kV/cm, exact times and all ten displayed values; unchanged strict relocated analysis passed. [RPC-229](docs/audit/reports/RPC-229-execution.md) verified all six published reference hashes, exact resolved plans (30 proposals / 546 points) and 1,296/1,296 final-version local tests (five warnings). Hosted cross-version, distribution and promotion gates remain required.
- Preserve all fourteen [scientific limitations](docs/research/SCIENTIFIC_LIMITATIONS.md). No experimental validation, general active 3D certification, continuum peak convergence, new calibration or solver-default change is implied. Final exact producer/reference hashes and release acceptance will be recorded before publication.

## 0.4.0

Released at the immutable tag v0.4.0 (commit `590f34362e1714c8fc4c6d3914689ab5237ec5ae`). Earlier preparatory evidence below remains historical.

### Fixed

- Ordinary active 2D Newton convergence accepts a provisional balanced trial only with a fresh subsequent convergence certificate.
- Precision-safe split-potential and grouped capacitive switching recovery preserve strict realized charge/current checks, including adjacent rounded companion handling at exact nearest residuals.
- Genuine Example 01 reference provenance regenerated after numerical corrections; strict relocated read-only analysis and existing regression assertions preserved.

### Numerical verification and scope

- One unseeded compact finite-feed 2D electrical cycle reached 11,000 s with 414 accepted native supersteps and no rejection. Experimental grouped split and growth settings remain opt-in for the documented configuration; product defaults and acceptance tolerances unchanged.
- Three matched temporal levels independently certified all 6,210 returned advances, both HV impulses and both flux-only transitions per level. All 170 adjacent-level accuracy gates and nine selected observed-order gates passed. See [consolidated evidence](docs/audit/reports/RPC-149-review.md).
- This is discrete numerical verification, not independent microscopic closure, spatial convergence, equilibrium, arbitrary active 3D or experimental validation. All fourteen [scientific limitations](docs/research/SCIENTIFIC_LIMITATIONS.md) retain their broader open scope.
- Final 0.4.0 metadata changes the simulation-input digest. RPC150 genuinely regenerated Example 01 at producing revision `07e4e9077ed8804b90c6e8bf7e16039c65da8120`, digest `e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620`; all four primitive NPZ hashes reproduced exactly, strict relocated analysis passed, and both Python regression jobs passed 722 tests on candidate `d88c9e9c645af9d15ae3e07012d362341ce58014`. Promotion validation remains pending. An official release requires explicit user authorization and verified annotated tag on main; this entry is preparatory only.

## 0.3.0

First release planned under the permanent develop → test → main workflow. Release publication and date are determined by the verified annotated tag `v0.3.0`, not by this preparatory changelog entry.

### Added

- Example 01, a named single-gap planar RPC irradiation/recovery experiment with independent physical and computational setups, a complete 200 s reference result, geometry inspection and GUI/CLI tutorial.
- A dedicated Examples section in the user manual, separate GUI-only and CLI-only workflows, and a time-aligned figure of prescribed HV, irradiation flux and central gap-averaged field from all 514 genuine stored potential states, with a marker for every stored state and ten saved snapshots highlighted separately.
- Regression tests for proposal resolution, null/absent HV feed in the auxiliary 3D geometry, GUI confirmation, reference protection and portable read-only analysis.
- Permanent development, testing and release policy, including scientific and software verification categories and Semantic Versioning.

### Fixed

- Charge-closure analysis no longer artificially samples above the common supported LUT field range merely to draw a curve.
- The 3D mesh builder accepts an explicitly null HV-feed configuration consistently with an absent key.
- GUI execution passes the user's affirmative confirmation to the CLI child without a second input prompt.
- The distributed Example 01 reference is protected against execution and resume; analysis remains available.

### Compatibility and verification

- This is a pre-1.0 release with restricted scientific scope, not a guarantee of stable public interfaces or complete experimental validation.
- No intentional changes to existing scientific proposal inputs, numerical equations, solver tolerances, measurement files or general result schema are included in the release preparation. Earlier accepted software changes and their evidence are recorded in the audit history.
- The change to package version affects the simulation-input digest because it includes pyproject.toml. The distributed reference must be genuinely regenerated under the final metadata. Earlier stores retain their original producing revision and digest; analyze them with compatible source rather than relabelling or overriding provenance.
- The original CLI and previous GUI reproductions of Example 01 agreed exactly in compared physical arrays and primitive file hashes (RPC-107). Release-specific regeneration and CI evidence will be recorded in the release acceptance report and tagged snapshot; this entry does not assert those gates have already passed.
- The existing 14 open scientific limitations remain in force. In particular, native finite-feed startup/shutdown, active 3D and continuum peak-field convergence are not certified. See [scientific limitations](docs/research/SCIENTIFIC_LIMITATIONS.md) and [release readiness](docs/release/READINESS.md).

## Previous baseline

The existing `v0.1.0-preproduction` tag is preserved as the earlier audit baseline. The historical annotated `v0.2.0` tag (2026-12-03, commit `322e0f6`, package metadata 0.1.0) is retained unchanged; it denotes a numerical verification milestone, not this release. Historical evidence remains in the repository; this changelog does not retroactively label it an official stable release.
