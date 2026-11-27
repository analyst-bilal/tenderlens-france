from html import escape


def formatted(value, spec):
    return "Unavailable" if value is None else format(value, spec)


def render(m, quality, sections):
    equal = m["allocation"]["equal"]
    cards = [
        ("Analytical award keys", f'{m["awards"]:,}'),
        ("Reported award value", "Unavailable" if m["award_cents"] is None else f'?{m["award_cents"]/1e11:,.2f}bn'),
        ("Buyers", f'{m["buyers"]:,}'),
        ("Supplier enterprises", f'{m["suppliers"]:,}'),
        ("HHI � equal allocation", f'{formatted(equal["hhi"], ",.2f")}'),
        ("Single-offer rate", f'{formatted(m["single_offer_rate"], ".1%")}'),
        ("Offer reporting coverage", f'{formatted(m["offer_reporting_rate"], ".1%")}'),
    ]
    parts = ["""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TenderLens France | DECP 2025</title><style>
:root{color:#172736;background:#eef3f5;font:16px system-ui,sans-serif}body{margin:0}
header{background:#102b3a;color:white;padding:32px max(5vw,20px)}h1{font-size:clamp(2rem,5vw,3.6rem);margin:0}
header p{color:#d5e8ed;max-width:850px;margin:.7rem 0}main{max-width:1250px;margin:auto;padding:24px}
nav{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}a{color:#126164}header a{color:#b0f2e6}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
article,section{background:white;border:1px solid #dae5ea;border-radius:12px;padding:16px}
article strong{display:block;font-size:1.65rem;color:#0a5558}section{margin:18px 0;overflow:auto}
h2{margin-top:0}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:8px;border-bottom:1px solid #e2ebef}th{background:#f1f7f8}
p{line-height:1.5}meter{width:min(35vw,300px);accent-color:#0d8379}details{margin:12px 0}
</style><header><h1>TenderLens France</h1><p>French public procurement awards � 2025 notification cohort � Ministry DECP valid-records export</p>
<nav><a href="#monthly">Monthly</a><a href="#supplier">Suppliers</a><a href="#participation">Participation</a><a href="#category">Categories</a><a href="#geography">Geography</a><a href="#quality">Data quality</a></nav></header><main><div class="cards">"""]
    parts.extend(f"<article>{escape(label)}<strong>{value}</strong></article>" for label, value in cards)
    parts.append("</div>")
    parts.append(f'<p>{quality["source_rows"]:,} source rows � {quality["conflicting_keys_excluded"]:,} conflicting keys excluded � {quality["invalid_key"]:,} invalid-key rows.</p>')

    def table(key, title, limit=20, note=""):
        columns, rows = sections[key]
        parts.append(f"<h3>{title}</h3><p>{note}</p><table><thead><tr>")
        parts.extend(f"<th>{escape(c.removesuffix('_cents').replace('_', ' ') + (' (EUR)' if c.endswith('_cents') else ''))}</th>" for c in columns)
        parts.append("</tr></thead><tbody>")
        for row in rows[:limit]:
            cells = []
            for col, value in zip(columns, row):
                if value is None:
                    value = "-"
                elif col.endswith("cents"):
                    value = f"?{value/100:,.2f}"
                else:
                    value = str(value)
                cells.append(f"<td>{escape(value)}</td>")
            parts.append("<tr>" + "".join(cells) + "</tr>")
        parts.append("</tbody></table>")

    parts.append('<section id="monthly"><h2>Monthly purchasing</h2>')
    monthly = sorted(sections["month"][1])
    high = max((r[2] or 0 for r in monthly), default=0) or 1
    for label, _, amount, *_ in monthly:
        if amount is None:
            continue
        parts.append(f'<div><b>{label}</b> <meter max="{high}" value="{amount}"></meter> ?{amount/1e11:,.2f}bn</div>')
    parts.append('</section><section id="supplier"><h2>Supplier concentration and dependency</h2>')
    parts.append(f'<p>Largest share {formatted(equal["largest_share"], ".2%")} � top five {formatted(equal["top_five_share"], ".2%")} � attributed value coverage {formatted(equal["value_coverage"], ".2%")}.</p>')
    parts.append('<p>Matched equal and first-listed use the same eligible keys. Equal uses the broader cohort; sole uses only one-enterprise keys.</p>')
    for scenario, values in m["allocation"].items():
        parts.append(f'<p>{escape(scenario.replace("_", " ").title())}: HHI {formatted(values["hhi"], ".2f")} � attributed value coverage {formatted(values["value_coverage"], ".2%")}</p>')
    a = m["audits"]
    parts.append(f'<p>{a["multi_cpv_groups"]:,} buyer-award combinations span multiple CPVs. '
                 f'{a["repeated_large_framework_groups"]:,} repeated large framework groupings are flagged for review.</p>')
    parts.append(f'<p>Excluding framework-linked keys: {a["excluding_framework_keys"]:,} keys; '
                 f'HHI {formatted(a["excluding_framework_hhi"], ".2f")}.</p>')
    table("supplier" + "s", "Top 10 suppliers by attributed value", 10)
    table("buyer_dependency", "Top 15 buyers by reported award value", 15,
          "Leading supplier share is calculated against each buyer's attributed value.")
    parts.append('</section><section id="participation"><h2>Participation</h2>')
    parts.append(f'<p>Median {formatted(m["median_offers"], "g")} offers � mean {formatted(m["mean_offers"], ".2f")} � {m["offers_at_least_100"]:,} awards with at least 100 reported offers.</p>')
    parts.append(f'<p>Mean below 100: {formatted(m["mean_offers_below_100"], ".2f")}. This sensitivity check excludes unusually high declared counts from the mean only.</p>')
    table("procedure", "Reported offers by procurement procedure", 30, "Single-offer rates use awards with positive reported offer counts.")
    parts.append('</section><section id="category"><h2>Procurement categories</h2>')
    table("category", "Top 15 CPV divisions by value", 15)
    table("cpv", "Top 15 detailed CPV codes by value", 15)
    parts.append('</section><section id="geography"><h2>Execution geography</h2>')
    table("department", "Top 15 source-declared department code groups", 15,
          f'{m["explicit_departments"]:,} awards carry a source-declared explicit department code. Padded and nonstandard strings are exploratory and remain separate.')
    parts.append('</section><section id="quality"><h2>Data quality and methodology</h2><ul>')
    parts.extend(f"<li>{escape(label.replace('_',' '))}: {count:,}</li>" for label, count in sorted(quality.items()))
    parts.append("""</ul><p>Uses consistent base award fields. Modification amounts are excluded. Allocation methods are analytical assumptions.
Reported award values can include framework amounts. Procurement shares describe observed awards and have no economically defined market denominator.
Source: French Ministry of the Economy / DAJ-OECP, Licence Ouverte 2.0.</p></section></main></html>""")
    return "".join(parts)
