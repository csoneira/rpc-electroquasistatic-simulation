# v0.5.0 release convergence

Status: feature frozen; proposed release, not tagged. User requested close and publish the current work on 2026-12-17. Normative [development and release policy](DEVELOPMENT.md) applies. Stable v0.4.0, main/test at 590f34362e1714c8fc4c6d3914689ab5237ec5ae (stable package 0.4.0); develop candidate package 0.5.0. Frozen functional candidate 03689c2ffcc093348261b4a641e1cdbe3e4679fd, independently certified simulation digest bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a (RPC-227; earlier RPC-225 reported value remains disputed). RPC-225 accepted; report revision 12e81bc14a6fad1d59d1a46f0b0a559bddf9a1ca. Subsequent changes limited to release blockers, necessary compatibility/documentation/metadata and genuine reference preparation, reviewed individually. No feature growth or research campaign.

| Gate | Objective | State / exit criterion |
| --- | --- | --- |
| G0 | End feature development | Accepted [RPC-225 review](../audit/reports/RPC-225-review.md). |
| G1 | Consolidated regression and compatibility | Accepted: final complete local suite 1296/1296 and exact stable/candidate plan snapshots, 30 proposals and 546 fixed experiments. [RPC-229 review](../audit/reports/RPC-229-review.md). |
| G2 | Final versioned candidate | Accepted: version 0.5.0 and release-facing documentation prepared; actual producer e110d13dd5cb80e5c2ac69d73ce4bd1333992079. [RPC-228 review](../audit/reports/RPC-228-review.md). |
| G3 | Genuine Example 01 reference | Accepted: genuine versioned regeneration, approved numerical bounds, strict relocation and all six published hashes verified. |
| G4 | Consolidated test branch validation | Local preflight and final complete regression accepted. Non-draft develop to test PR exact-head hosted Python 3.10/3.11 regression, distribution and applicable docs checks pending; squash promotion then exact test push CI required. |
| G5 | Official stable publication | Pending. Present acceptance report; explicit user approval of exact release candidate before history-preserving test to main merge. Verify integrated product tree and post-merge CI. Immutable annotated v0.5.0 tag only on verified main; release notes and branch reconciliation. |

Scope: modular physical-field charge response, mandatory input and physical K, native matched direct/structured/explicit paths, supported 2D and 3D disk geometries, independent common-measure overlap, explicit finite-cell and descriptor-aware Dirac interfaces, restricted offline tabulated disk endpoint accounting. These are scoped numerical/software results, not experimental or continuum validation. Release description and compatibility inventory prepared in changelog and scope manual. Preserve production defaults unless a reviewed release-blocking correction requires otherwise. Deferred: arbitrary curved finite-spread quadrature, continuous curved profiles, extruded/clipped adapters, independent multigap providers, implicit derivative contract, new runtime selection, broad spatial convergence and new calibrations. Maintain all [scientific limitations](../research/SCIENTIFIC_LIMITATIONS.md).

Use local-first bounded packets. Do not repeat successful exact-source evidence unnecessarily, but the final versioned release must pass complete required gates. No unapproved promotions, release, scientific data changes, ref rewrites or tolerance relaxation. This file is a release plan, not an alternative to the sole live handover.

2026-12-17: [RPC-226 review](../audit/reports/RPC-226-review.md) establishes identical 109 committed fingerprint inputs across frozen and blocked candidates. The earlier digest is disputed; G1 remains open until independent reproduction and consolidated evidence. No simulation input, reference or version change authorized by RPC-227.

RPC-227 independently reconciled the current digest; the older value remains historically disputed. Only the known stale reference failed the full suite. RPC-228 combines G2 metadata and G3 genuine regeneration in an atomic publication to avoid an incompatible version-only remote candidate. No production source/config/test changes.

RPC-228 genuinely regenerated Example 01 under final package 0.5.0 with all previous numerical gates and unchanged strict relocated regression passed. RPC-229 validates the published bytes and complete resolved plans, then performs one final-version complete local regression. No scientific feature growth or reference changes authorized.

RPC-229 passed final local verification and complete plan compatibility. Freeze product and coordination head for hosted promotion review; no Codex execution pending. G5 still requires explicit approval.
