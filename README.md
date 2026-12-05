# TenderLens France

French public procurement intelligence using Python, SQLite, an offline HTML dashboard, and applied competition economics. The frozen 2025 Ministry export contains **258,912 source rows**. The pipeline retains **219,072 analytical award keys** after validation and conflict review.

## What the 2025 release shows

- **Coverage.** The 219,072 retained analytical award keys span 14,603 buyers and 56,791 identified supplier enterprises. An award key can represent a lot or declaration.
- **Competition indicators.** Among 188,619 keys with a positive reported offer count, 25.10% had one offer and the median was three. The denominator excludes missing, zero, and otherwise non-positive counts.
- **How to use it.** Start in the dashboard with a buyer or supplier view, then use the methodology to check the reporting denominator and how multi-supplier values are allocated. Treat concentrations as patterns in the observed awards.

- [English executive brief](release-executive-en.md) and [synthèse française](release-executive-fr.md)
- [Methodology and PowerShell reproduction](annual-release-methodology.md)
- [Offline HTML dashboard](dashboard-release.html) and [reconciled results](release-results.json)
- [Supplier view screenshot](release-suppliers.png)
- [Release readiness and limitations](release-readiness.md)
- [AI-assisted portfolio materials and exercises](release-career.md)
- [Original 25-record pilot](MVP.md) and [historical annual results](annual-results.json)

![TenderLens annual dashboard in Microsoft Edge](release-dashboard.png)

Run `./run-release.ps1 -Source <official-csv>`. For a verified previous package, also pass `-Resume`. Award keys can represent lots or declarations, and reported amounts include framework amounts. Procurement concentration describes the observed awards. Original project software is licensed under the [MIT License](LICENSE). Official DECP data remains separately governed by Open Licence 2.0.
