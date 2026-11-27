# Annual DECP methodology

## Source and reproduction

Publisher: French Ministry of the Economy, DAJ/OECP. [Official dataset and licence](https://data.economie.gouv.fr/explore/dataset/decp-2022-marches-valides/), Licence Ouverte v2.0. [Official schema](https://schema.data.gouv.fr/139bercy/format-commande-publique/).

Retrieved 27 November 2026 through the approved browser. [Download the filtered official CSV](https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/decp-2022-marches-valides/exports/csv/?delimiter=%3B&use_labels=false&where=datenotification%20%3E%3D%20%272025-01-01%27%20and%20datenotification%20%3C%20%272026-01-01%27). Filter: notification date ≥ 2025-01-01 and < 2026-01-01. No pagination or row limit on the export. The records count endpoint with the same filter returned 258,912 and the CSV parser counted 258,912 data rows. This is the full accessible notification-year export of the Ministry's valid-records dataset on that date. The upstream dataset can change and excludes records missing its regulatory validation criteria.

- Raw size: 145,427,960 bytes.
- SHA-256: `ab6c33843cf27b38bd129082016acab171affa7e0eb1e3fb9bb826a71b2a0448`.
- Format: UTF-8, semicolon-delimited, machine field names.
- Windows copy: `Datasets/decp-2025-official.csv`. Raw data and generated SQLite are excluded from GitHub.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m unittest -v test_annual
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe annual.py PATH_TO_OFFICIAL_CSV
```

Use Python 3.13 by full path if the Windows Store alias shadows it. If a later source snapshot changes, independently verify its count and pass `--expected-rows`. Outputs under `output/annual/` include dashboard.html, annual.sqlite, results.json and CSV tables for months, CPV divisions and codes, procedures, explicit execution departments, suppliers, buyer dependency and high offers.

## Award construction

1. Require a 14-digit buyer identifier, nonempty award ID, formatted CPV and 2025 notification date. The analytical key is buyer identifier + award ID + CPV. 1,214 rows failed key validation. A contract reported under multiple genuine CPVs or distinct IDs is not consolidated without independent linkage.
2. Convert positive decimal award amounts to integer cents. Use declared base award fields. 47,814 source rows carried a modification ID. Modification values, dates and supplier fields are not added to the base amount. Consistent base fields can be retained even on a row carrying modification fields.
3. Collapse repeated normalized signatures within a key. Signatures include notification date, base amount, positive offers, procedure, explicit department and normalized supplier identity/unsupported status. 191 incoming rows matched an already-seen signature. Exclude all 9,331 valid keys with conflicting signatures from headline indicators rather than assume a preferred source. Changes in a reported field can explain a conflict even if the value itself agrees.
4. Roll up syntactically valid 14-digit SIRETs to their 9-digit SIREN and accept syntactically valid SIRENs. Count observed identified enterprises and deduplicate establishments within an award. 672 retained awards had unsupported populated supplier IDs. These awards remain in the value denominator but are excluded from allocation. No check-digit or live register validation is implied.
5. Use only explicit department-coded execution locations. 81,957 awards qualify. The official data also contains postcodes, commune codes and region codes. They require validated geographic correspondence before they can be combined with department codes.

## Indicators

- Participation denominator: awards with a positive integer reported offer count. Coverage is denominator divided by retained awards. The median and mean use that same denominator. The below-100 mean is a sensitivity diagnostic, not a correction.
- Supplier share denominator: total attributed value under each scenario. Equal shares across identified enterprises form the base case. The first-listed scenario has ordering meaning only as a sensitivity assumption. Sole-enterprise awards form a narrower coverage scenario. Attributed amounts reconcile exactly to contract amounts for each included award. HHI is 10,000 times the sum of squared shares. Buyer dependency uses each buyer's attributed value, with coverage reported alongside it.
- Award value is a sum of reported base amounts, including framework values where published. It is neither cash expenditure nor independently verified realized purchases. Multiple distinct award IDs can report a common programme ceiling. July includes multiple €2.4bn training framework declarations sharing a buyer and programme, which should be reviewed before interpreting a spending spike.
- The three highest offer counts (744,168, 280,000 and 70,000) equal the respective numeric award amounts in euros. This is consistent with possible source field errors and remains unverified. There are 1,057 retained records with ≥100 offers. The untrimmed mean is 12.99 and the mean below 100 is 6.09. The median is 3.
- CPV, month and procurement procedure are descriptive splits. Programme scope, procedure choice, reporting differences and award-value outliers affect comparisons. DECP records observed awards and reported counts. It does not define product or geographic markets, identify losing bidders, or establish anticompetitive conduct.

### Geographic code review

The geographic export groups source-declared department code strings. It is not a validated department register. The 128 groups include padded and nonstandard codes (for example `006` and `06`). They are left separate to preserve source traceability. Treat the geographic view as exploratory until those codes are normalized against an official reference. The annual headline KPIs use the full retained award cohort.
