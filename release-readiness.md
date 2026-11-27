# TenderLens France release readiness

Scope: private PR #1, remediation of reviewed commit `56c6cc26b2d3acf32a3e53cf67e1cc930a952021`. The pilot and the historical annual results, documentation and snapshot are preserved. Use [release methodology](annual-release-methodology.md) for the current implementation.

| Finding | Status and evidence |
|---|---|
| TL-001 | Matched. Equal and first-listed sensitivity use identical eligible keys, independently checked from SQLite. Broader equal and sole-enterprise figures remain separate. No eligible ambiguous ordering in the frozen run. |
| TL-002 | Audited. 2,930 multi-CPV buyer-award combinations and 49 repeated large framework groups. Published separate stress tests without changing headline inclusion. Potential legal-contract duplication remains unverified. |
| TL-003 | Audited. 9,331 conflicting keys with differing fields and amount bounds, plus category exclusion rates. Aggregate minimum and maximum reported amounts are ?4.31bn and ?15.15bn, respectively. Neither figure estimates omitted spending. |
| TL-004 | Tested. Synthetic registered-snapshot run checks independent expected counts, value, HHI, rejections, dashboard, and checkpoint recovery. |
| TL-005 | Implemented. Empty annual cohort, missing offers and absent allocations yield null metrics when undefined. Zero counts remain literal counts. |
| TL-006 | Tested. Invalid values, exact signed integer ceiling, overflow, and sub-cent rounding checked. Two source rows needed sub-cent rounding, with no change to headline value. |
| TL-007 | Implemented. Strict semicolon schema, duplicate headers, row widths and CSV quoting checked. Recoverable row rejections and structural failure reasons are explicit. |
| TL-008 | Tested. Left join preserves buyers with no attribution. Positive reported value with no allocation yields zero coverage and undefined dependency. |
| TL-009 | Scoped limitation. No authoritative code crosswalk was validated. Source-declared geography is exploratory and has no effect on non-geographic totals. |
| TL-010 | Tested. Dashboard displays 6.09 for the mean below 100 offers and explains the restriction. |
| TL-011 | Tested. Versioned package, SHA-256 manifest, validated resume, tamper detection and simulated interrupted pointer replacement. Unreferenced intermediate directories may persist without changing the current package. |
| TL-012 | Implemented. Release README and summaries describe the offline HTML dashboard. Historical Power BI notes describe a proposed setup, with no PBIX claim. |
| TL-013 | Implemented. English and French summaries distinguish analytical award keys, reported base amounts, and legal contracts. |
| TL-014 | Approval pending. MIT proposal only. Reuse rights for code remain undecided. This does not affect numerical correctness or internal review. |
| TL-015 | Implemented. Ignores environments, common credential files, raw data and databases and preserves the pilot CSV. |
| TL-016 | Configured. GitHub Actions runs pilot, unit and synthetic integration tests. The real snapshot is kept local. Check hosted execution on PR #1 before merging. |
| TL-017 | Implemented. Annual production integrity, monetary and allocation checks raise explicit exceptions. |
| TL-018 | Tested. The high-offers export includes reported value and flags numerical equality with euros. |
| TL-019 | Tested. The launcher validates registered size, SHA-256, filter window and row count. The integration test rejects altered source bytes. |
| TL-020 | Implemented. Career drafts disclose AI assistance and reserve individual competency claims for independently demonstrated skills. |

## Findings and comparison with the reviewed run

The snapshot SHA-256 remains `ab6c33843cf27b38bd129082016acab171affa7e0eb1e3fb9bb826a71b2a0448`. The 258,912 source rows, 219,072 retained keys, 14,603 buyers, 56,791 identified enterprises, ?382.47467278973bn and headline offer and HHI metrics are unchanged. The original annual results remain in `annual-results.json`. New figures reflect additional diagnostics, not headline corrections.

- Matched equal HHI 49.86 and first-listed 52.68, each covering 99.56% of reported amount. Sole-enterprise HHI 59.82 covers 83.60%.
- Counting only the maximum reported amount in each multi-CPV group would remove ?2.77bn from the recorded sum. Counting one amount per repeated large framework group would remove ?120.86bn. These are independent mechanical stress tests and should not be combined.
- Excluding 96,408 framework-linked keys leaves 122,664 keys, ?67.24bn of reported amounts and equal-split HHI 56.75. This sensitivity is not an estimate of realized expenditure.
- Among 188,619 keys with offers, 47,350 reported one offer. Median 3, mean 12.99, restricted mean 6.09. Buyer-by-CPV export has 115,358 groups with sample-size and attribution coverage flags.

## Validation and release recommendation

Run `./run-release.ps1` and then `./run-release.ps1 -Resume` for the frozen snapshot. Tests cover prior pilot, annual units, synthetic integration, interrupted publication and independent SQLite-to-CSV/JSON/HTML reconciliation. The committed dashboard is a generated HTML snapshot with browser screenshots. No raw bulk data, credential file or generated database is part of the PR release.

Recommendation: merge after hosted checks pass and the maintainer accepts that geography is exploratory. Keep the repo private and leave software licensing for a separate explicit decision. Award-key deduplication cannot establish unique legal-contract counts and the concentration metrics do not establish economic market concentration.

## Review and QA evidence

- Remediation commit: d5f7a8045a0000013098c60359ede6d31050478e. [Private pull request #1](https://github.com/analyst-bilal/tenderlens-france/pull/1). The branch is updated by fast-forward only.
- The Windows PowerShell build and validated resume both exited successfully. Independent verification checked allocation membership and totals, offer data, dashboard headlines and all four complete segment totals.
- [Hosted validation for the remediation commit](https://github.com/analyst-bilal/tenderlens-france/actions/runs/45921087288) completed successfully, including the pilot and seven annual tests. The full-source run remains a local, reproducible step.
- Browser review found legacy cents headers over euro-rendered values. The presentation follow-up changes these headings to EUR, without changing numerical data or the historical dashboard.
- The release diff was allowlisted and checked for common credential patterns and local user paths. The dashboard and screenshots use public-source buyer/supplier business identifiers and aggregates. No raw bulk CSV, generated SQLite database, private user file or secret was included.
