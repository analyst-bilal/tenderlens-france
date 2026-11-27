# Annual development progress - 27 November 2026

- Checked local worktree; pilot files and output were preserved. Pilot verification passed. Created remote development branch annual-decp-2025 from private main.
- Downloaded the official filtered bulk CSV in the supported browser. Compared the CSV count (258,912) with the same Ministry records query (258,912). Recorded 145,427,960 bytes and SHA-256 in annual-methodology.md.
- Ran the standalone source profile and reviewed key repetitions, supplier identifier types, modifications, and geographic code types. Added annual.py, annual.sql, annual_dashboard.py and test_annual.py, reusing the pilot amount parser.
- Ran `python -m unittest -v test_annual` and `python annual.py ../../Datasets/decp-2025-official.csv` in the project virtual environment. Produced annual.sqlite, results.json, eight CSV outputs and dashboard.html. Independently reconciled counts and value for each full segment table, validated all three allocation scenarios at award level, and verified the date filter.
- Investigated the largest offer counts directly in the raw export and documented the probable field-quality issue. Added English and French reports and career exercises.
- Standard Power BI installation path and Appx query returned no installation. WinGet alias could not run in this terminal and the browser could not open the Microsoft Store handoff. The offline HTML dashboard is the working deliverable.
- Rendered the dashboard in headless Microsoft Edge with Playwright. Verified all six sections, checked the year headline, and followed supplier navigation before capturing two genuine PNG screenshots.
- Direct git ls-remote to GitHub failed under local network restrictions. Remote work uses the connector and a non-forced branch update based on the preserved pilot commit, while the Windows directory remains the authoring copy.
- User approved launching the official Power BI installer. The Microsoft Download Center page opened, but the download did not complete and no installer was available to verify or launch.
- Opened private pull request #1 on annual-decp-2025. Initial annual commit b9af393172792248189538df0413efa43be32e85. Follow-up geography caveat commit 56c6cc26b2d3acf32a3e53cf67e1cc930a952021.
- Checked explicit department-code groups and found padded and nonstandard source codes. Kept the geographic view exploratory and documented that it has not been normalized against an official register.

## Review remediation

- Completed the frozen-snapshot run and checkpoint resume using run-release.ps1, preserving the 25-record pilot and the earlier annual outputs.
- Added release-readiness.md, release-manifest.json and annual-release-methodology.md. Remediation commit d5f7a8045a0000013098c60359ede6d31050478e is in private PR #1.
- Verified hosted validation job 140251724459 (pilot and seven annual tests). Browser review identified amount-column labels for a presentation follow-up.
