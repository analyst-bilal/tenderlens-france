# TenderLens France

Python 3.13 and SQLite pipeline for official French public procurement award records. From this directory run:

```powershell
.\.venv\Scripts\python.exe pipeline.py
.\.venv\Scripts\python.exe verify.py
```

No third-party dependencies. Use `--input` with a CSV using lowercase API field names or an official records JSON response containing `results`. Use `--output` to select a separate output directory. The default output contains a SQLite database and four CSVs.

The source is the French Ministry of the Economy, DAJ/OECP, [DECP - Arr�t� du 22/12/2022 - March�s](https://www.data.gouv.fr/datasets/donnees-essentielles-de-la-commande-publique-decp-arrete-du-22-12-2022-marches), Licence Ouverte / Open Licence 2.0. [Official schema](https://schema.data.gouv.fr/139bercy/format-commande-publique/). On 27 November 2026 the [records endpoint](https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/decp-2022-marches-valides/records) was queried with `where=datenotification >= '2025-01-01' and datenotification < '2026-01-01'`, `order_by=datenotification desc, acheteur_id, id, codecpv` and `limit=100`. The response reported 258,912 matching records. The pilot CSV transcribes the first 25 displayed records and retains the analytical fields. Every record has a notification date of 31 December 2025 and a single declared supplier.

| Pilot metric | Value |
|---|---:|
| Awards / buyers / supplier enterprises | 25 / 16 / 23 |
| Reported award value | ?51,988,554.80 |
| Attributed value coverage | 100% |
| Largest supplier share | 32.06% |
| HHI (0-10,000 scale) | 2,071.05 |
| Single-offer awards among awards with known positive offer counts | 4 / 25 (16%) |
| Mean reported offers | 24.24 |

The award key is buyer identifier, award ID and CPV. Identical analytical duplicates collapse and conflicts stop the run. Supplier metrics use enterprise-level SIRENs. The pipeline splits multi-supplier awards equally among identified enterprises and excludes awards with unsupported populated supplier identifiers from value allocation. The HHI sums squared shares of attributed award value. Missing and nonpositive offer counts are excluded from the rate denominator. Two records with 228 reported offers substantially affect the mean.

The pilot is ordered, drawn from one date and unsuitable for national inference. Published award amounts can include framework values and differ from realized spending. Offers received measure participation reported by buyers. Losing bidders cannot be identified from these records.
