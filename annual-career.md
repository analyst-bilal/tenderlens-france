# TenderLens France | Portfolio materials

## CV bullets

- Built and tested a Python/SQLite procurement intelligence pipeline that reconciled 258,912 official French DECP source rows and retained 219,072 award records for analysis.
- Built an offline executive dashboard covering supplier concentration, buyer dependency, bid participation, CPV categories and purchasing patterns, with explicit coverage and allocation sensitivity.
- Investigated unusual bid counts and compared a median of three offers with reported and restricted means to explain the effect of data quality on executive KPIs.

## LinkedIn draft — English

I built TenderLens France to find out what French public procurement award data can tell us about supplier dependency and participation. I turned 258,912 official DECP rows into a validated analytical table of 219,072 awards using Python and SQLite. The median was three offers among awards with reported positive counts. The largest count exactly matched its declared award amount, which led me to add a sensitivity view alongside the headline metric. The dashboard also shows how joint-award allocation changes supplier concentration measures.

## Proposition LinkedIn — français

J’ai développé TenderLens France pour analyser la dépendance aux fournisseurs et la participation dans la commande publique. À partir de 258 912 lignes officielles des DECP, j’ai construit une base de 219 072 marchés exploitables avec Python et SQLite. La médiane est de trois offres parmi les marchés renseignant un nombre positif. Les valeurs atypiques m’ont amené à ajouter une analyse de sensibilité, ainsi qu’un suivi de la couverture des indicateurs.

## Interview and practical exercises

1. **Defend the denominator.** Explain why the single-offer rate uses 188,619 reported awards and how to present missingness separately. Recalculate the rate from `results.json`. Expected: 47,350 / 188,619 = 25.10%.
2. **Prevent double counting.** Load an award plus two amendment rows with the same base signature into a test CSV. Predict the retained key count and contributions to award value. Then change one base field and explain why the key is excluded.
3. **Explain a sensitivity test.** Start with €100 awarded jointly to A and B and €100 to A alone. Compute HHI under equal split, first-listed A and sole-only. Expected: 6,250, 10,000, 10,000. Sole-only covers half the value.
4. **Translate findings to a business question.** Pick a buyer from `buyer_dependency.csv`. Explain which CPV categories and time horizon to inspect before interpreting the leading supplier share as a dependency.
5. **Investigate a reporting anomaly.** Query the five largest offer counts from SQLite, locate them in the bulk source and compare against amounts. Explain why a suspect value should be preserved with a quality flag rather than silently capped.
