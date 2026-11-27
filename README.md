# tenderlens-france
French public procurement intelligence using Python, SQL, Power BI and competition economics to analyse supplier concentration, procurement participation and dependency risks.


## 2025 annual analysis

TenderLens France profiles reported award value, supplier concentration, buyer dependency and offer participation across the Ministry's 2025 DECP notification cohort. The official export contains **258,912 source rows**. The analysis retains **219,072 awards** after key and consistency checks.

- [Executive report](annual-executive-report.md) and [synthèse française](annual-synthese-fr.md)
- [Technical methodology and reproduction](annual-methodology.md)
- [Offline dashboard](dashboard-2025.html) (download and open in a browser) and [verified results](annual-results.json)
- [Supplier and buyer-dependency screenshot](dashboard-suppliers.png)
- [Portfolio materials and practical exercises](annual-career.md)
- [Original 25-record pilot](MVP.md)

![TenderLens 2025 executive dashboard screenshot](dashboard-preview.png)

Run the documented Python commands to regenerate the dashboard, SQLite database and CSVs from the official snapshot. The reported values include framework declarations. Supplier concentration is measured over observed procurement awards.
