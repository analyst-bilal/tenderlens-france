# TenderLens 2025 Power BI implementation kit

Run tenderlens_export.py with the annual SQLite database identified by output/annual/CURRENT, the corresponding annual-results.json, and a private export directory. The script checks the local release totals and allocation HHI before writing validation.json. Use the release-resolved files and retain source attribution and the raw archive outside Git.

## Power Query

Create text parameter ExportFolder. Create the following function as LoadCsv. Call it for each file using the typing table below.

```powerquery
(name as text, types as list) as table =>
let
    Raw = Csv.Document(File.Contents(ExportFolder & "/" & name & ".csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Header = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Header, types, "en-US")
in
    Typed
```

| Query | Text fields | Other fields |
|---|---|---|
| Awards | AwardKey, Buyer, CPV, Procedure, Department | Day date; AmountCents and Offers Int64.Type |
| AwardSuppliers | AwardKey, Supplier | |
| Allocation | AwardKey, Supplier, Scenario | Cents Int64.Type |
| Buyers | Buyer | |
| Suppliers | Supplier | |
| Procurement | CPV | |
| Dates | | Day date |

Add a contiguous calendar if time-intelligence functions are required. Create single-direction 1:* relationships from Buyers, Procurement and Dates to Awards, from Awards to both fact-detail tables on AwardKey, and from Suppliers to both fact-detail tables on Supplier. Add a disconnected Scenario selection or a single-direction Scenario dimension connected only to Allocation. Avoid reverse filtering the award table through the supplier bridge. For supplier-specific award counts use a separately named distinct bridge count.

## Measures

```dax
Analytical award keys = COUNTROWS(Awards)
Reported base EUR = DIVIDE(SUM(Awards[AmountCents]), 100)
Buyers in scope = DISTINCTCOUNT(Awards[Buyer])
Identified suppliers = DISTINCTCOUNT(AwardSuppliers[Supplier])
Supplier award keys = DISTINCTCOUNT(AwardSuppliers[AwardKey])
Reported offers = COUNT(Awards[Offers])
Single offers = CALCULATE([Analytical award keys], KEEPFILTERS(Awards[Offers] = 1))
Single offer share = DIVIDE([Single offers], [Reported offers])
Offer coverage = DIVIDE([Reported offers], [Analytical award keys])
Median offers = MEDIAN(Awards[Offers])
Attributed EUR =
IF(
    HASONEVALUE(Allocation[Scenario]),
    DIVIDE(SUM(Allocation[Cents]), 100)
)
Coverage eligible value =
DIVIDE(
    CALCULATE([Attributed EUR], REMOVEFILTERS(Suppliers)),
    [Reported base EUR]
)
Supplier portfolio share =
DIVIDE([Attributed EUR], CALCULATE([Attributed EUR], REMOVEFILTERS(Suppliers)))
Supplier HHI =
VAR Market = CALCULATE([Attributed EUR], REMOVEFILTERS(Suppliers))
RETURN
IF(
    Market > 0,
    CALCULATE(
        10000 * SUMX(VALUES(Suppliers[Supplier]), POWER(DIVIDE(CALCULATE([Attributed EUR]), Market), 2)),
        REMOVEFILTERS(Suppliers)
    )
)
```

Use Allocation[Scenario] as an explicitly single-select slicer initially set to equal. Filter through dimension fields only. Supplier HHI ignores supplier dimension selections and uses the selected award slice and allocation scenario as its market. It uses allocated amount as denominator. Coverage uses the reported base amount. Format EUR, shares and HHI consistently.

## Report pages and verification

| Page | Visuals and interaction |
|---|---|
| Executive procurement | KPI cards and monthly base EUR trend. Drill from CPV group (first two digits) to CPV code. |
| Supplier concentration | Supplier share and awarded keys, ranked by allocated EUR. Scenario control and HHI card. |
| Buyer dependency | Buyer matrix with supplier rows, attributed EUR and supplier share within buyer context. Drill through by Buyer. |
| Competition and offers | Single-offer share by procedure, median offers and reporting coverage. Add a distribution for reported offers. |
| Data quality and methodology | Offer and allocation coverage cards, missing departments, scenario definitions, source date and baseline comparison. |

Test unsliced counts against validation.json, then test a buyer, a month and each allocation scenario against SQLite grouped filters. Confirm that single-offer share is 47,350 / 188,619 and equal and first HHI round to 49.86 and 52.68. Confirm an invalid or multi-select scenario leaves allocated amounts blank. Verify visual interactions and capture screenshots in Power BI Desktop.

Award keys are analytical records. Reported base values can include framework amounts and should never be interpreted as realized expenditure. The local SQLite reconciliation passed. Power Query and DAX still require verification in Desktop.
