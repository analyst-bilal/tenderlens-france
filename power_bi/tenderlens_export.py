import argparse
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path


def export(db, target, name, query, headers=None):
    cursor = db.execute(query)
    with (target / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers or [c[0] for c in cursor.description])
        writer.writerows(cursor)


def main(source, baseline, target):
    target.mkdir(parents=True, exist_ok=True)
    key = "json_array(buyer,award,cpv)"
    with sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True) as db:
        export(db, target, "Awards", f"SELECT {key} AS AwardKey, buyer AS Buyer, cpv AS CPV, day AS Day, amount AS AmountCents, offers AS Offers, procedure AS Procedure, department AS Department FROM annual_awards")
        export(db, target, "AwardSuppliers", f"SELECT {key} AS AwardKey, supplier AS Supplier FROM annual_suppliers")
        export(db, target, "Allocation", f"SELECT {key} AS AwardKey, supplier AS Supplier, scenario AS Scenario, cents AS Cents FROM allocation")
        export(db, target, "Buyers", "SELECT DISTINCT buyer AS Buyer FROM annual_awards")
        export(db, target, "Suppliers", "SELECT DISTINCT supplier AS Supplier FROM annual_suppliers")
        export(db, target, "Procurement", "SELECT DISTINCT cpv AS CPV FROM annual_awards")
        export(db, target, "Dates", "SELECT DISTINCT day AS Day FROM annual_awards")
        cols = "count(*), count(distinct buyer), sum(amount), count(offers), sum(offers=1)"
        actual = dict(zip(("awards","buyers","award_cents","reported_offers","single_offers"), db.execute("SELECT " + cols + " FROM annual_awards").fetchone()))
        actual["suppliers"] = db.execute("SELECT count(distinct supplier) FROM annual_suppliers").fetchone()[0]
        amounts = defaultdict(list)
        for scenario, cents in db.execute("SELECT scenario,sum(cents) FROM allocation GROUP BY scenario,supplier"):
            amounts[scenario].append(cents)
    reference = json.loads(baseline.read_text(encoding="utf-8"))["overview"]
    for name, value in actual.items():
        if value != reference[name]:
            raise ValueError(f"{name}: {value} differs from baseline {reference[name]}")
    actual["allocation"] = {}
    for name, items in amounts.items():
        total = sum(items)
        hhi = 10000 * sum((value / total)**2 for value in items)
        actual["allocation"][name] = {"attributed_cents": total, "hhi": hhi}
        if name in reference["allocation"]:
            expected = reference["allocation"][name]
            if total != expected["attributed_cents"] or abs(hhi - expected["hhi"]) > 1e-7:
                raise ValueError(f"{name} allocation differs from baseline")
    (target / "validation.json").write_text(json.dumps(actual, indent=2), encoding="utf-8")
    print(json.dumps(actual, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("source", "baseline", "target"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    main(args.source, args.baseline, args.target)

