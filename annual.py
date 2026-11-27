import argparse
import csv
import hashlib
import html
import json
import re
import sqlite3
import statistics
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import cents, ROOT

UNKNOWN = {"", "CDL", "MQ NC", "Sans objet"}
SCENARIOS = ("equal", "first", "sole")


def normalize(row):
    key = tuple(row[k].strip() for k in ("acheteur_id", "id", "codecpv"))
    notification = date.fromisoformat(row["datenotification"])
    if not re.fullmatch(r"[0-9]{14}", key[0]) or not key[1] or not re.fullmatch(r"[0-9]{8}-[0-9]", key[2]):
        raise ValueError("invalid_key")
    if notification.year != 2025:
        raise ValueError("outside_2025")
    amount = cents(row["montant"])
    offer = row["offresrecues"].strip()
    offers = int(offer) if re.fullmatch(r"[0-9]{1,10}", offer) and int(offer) > 0 else None
    suppliers = []
    unsupported = False
    for i in range(1, 4):
        raw = row[f"titulaire_id_{i}"].strip()
        kind = row[f"titulaire_typeidentifiant_{i}"].strip().upper()
        if kind == "SIRET" and re.fullmatch(r"[0-9]{14}", raw):
            suppliers.append(raw[:9])
        elif kind == "SIREN" and re.fullmatch(r"[0-9]{9}", raw):
            suppliers.append(raw)
        elif raw not in UNKNOWN:
            unsupported = True
    suppliers = tuple(dict.fromkeys(suppliers))
    # Compare supplier identity regardless of declared slot order.
    geo = row["lieuexecution_code"].strip()
    geo_type = row["lieuexecution_typecode"].strip()
    department = geo.upper() if "partement" in geo_type and re.fullmatch(r"[0-9]{2,3}|2[ABab]", geo) else None
    base = (notification.isoformat(), amount, offers, row["procedure"].strip() or "Unknown",
            department, tuple(sorted(suppliers)), unsupported)
    return key, base, suppliers


def ingest(path):
    quality = Counter()
    groups = defaultdict(dict)
    extremes = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            quality["source_rows"] += 1
            quality["rows_with_modification"] += row["idmodification"].strip() not in UNKNOWN
            try:
                key, base, order = normalize(row)
            except ValueError as error:
                quality[str(error)] += 1
                continue
            quality["rows_without_valid_amount"] += base[1] is None
            quality["rows_without_positive_offers"] += base[2] is None
            quality["rows_with_multiple_identified_enterprises"] += len(order) > 1
            quality["rows_with_unsupported_supplier"] += base[6]
            declarations = groups[key]
            if base in declarations:
                quality["repeated_analytical_rows"] += 1
                if declarations[base] != order:
                    declarations[base] = ()
                    quality["slot_order_disagreements"] += 1
            else:
                declarations[base] = order
    quality["distinct_valid_keys"] = len(groups)
    for key, declarations in groups.items():
        if len(declarations) > 1:
            quality["conflicting_keys_excluded"] += 1
            continue
        base, order = next(iter(declarations.items()))
        if base[2] is not None and base[2] >= 100:
            extremes.append((*key, base[0], base[2], base[3]))
    return groups, quality, sorted(extremes, key=lambda r: -r[4])


def allocation(amount, suppliers, order, scenario):
    if not amount or not suppliers:
        return []
    if scenario == "first":
        return [(order[0], amount)] if order else []
    if scenario == "sole" and len(suppliers) != 1:
        return []
    share, remainder = divmod(amount, len(suppliers))
    return [(supplier, share + (i < remainder)) for i, supplier in enumerate(suppliers)]


def shares(values):
    total = sum(values)
    ranked = sorted(values, reverse=True)
    if not total:
        return (0, None, None, None)
    return (total, ranked[0] / total, sum(ranked[:5]) / total,
            10000 * sum((value / total) ** 2 for value in values))


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def fetch(db, query, args=()):
    cursor = db.execute(query, args)
    return [c[0] for c in cursor.description], cursor.fetchall()


def build(source, output, expected_rows):
    groups, quality, extremes = ingest(source)
    if quality["source_rows"] != expected_rows:
        raise ValueError(f"Expected {expected_rows} source rows; received {quality['source_rows']}")
    with source.open("rb") as stream:
        fingerprint = hashlib.file_digest(stream, "sha256").hexdigest()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        stage = Path(directory)
        with closing(sqlite3.connect(stage / "annual.sqlite")) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript((ROOT / "annual.sql").read_text(encoding="utf-8"))
            for key, declarations in groups.items():
                if len(declarations) != 1:
                    continue
                base, order = next(iter(declarations.items()))
                day, amount, offers, procedure, department, suppliers, unsupported = base
                buyer, award, cpv = key
                db.execute("INSERT INTO annual_awards VALUES (?,?,?,?,?,?,?,?)",
                           (buyer, award, cpv, day, amount, offers, procedure, department))
                db.executemany("INSERT INTO annual_suppliers VALUES (?,?,?,?)",
                               [(*key, supplier) for supplier in suppliers])
                quality["awards_with_multiple_identified_enterprises"] += len(suppliers) > 1
                quality["awards_with_unsupported_supplier"] += unsupported
                if unsupported:
                    continue
                for scenario in SCENARIOS:
                    db.executemany("INSERT INTO allocation VALUES (?,?,?,?,?,?)",
                                   [(scenario, *key, s, v) for s, v in allocation(amount, suppliers, order, scenario)])
            db.commit()
            export(db, stage, quality, extremes, fingerprint)
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
        for item in stage.iterdir():
            item.replace(output / item.name)


def export(db, stage, quality, extremes, fingerprint):
    overview = fetch(db, """SELECT COUNT(*) awards, COUNT(DISTINCT buyer) buyers,
        (SELECT COUNT(DISTINCT supplier) FROM annual_suppliers) suppliers,
        SUM(amount) award_cents, COUNT(amount) valid_amounts, COUNT(offers) reported_offers,
        SUM(offers=1) single_offers, AVG(offers) mean_offers,
        SUM(department IS NOT NULL) explicit_departments FROM annual_awards""")[1][0]
    columns = ["awards", "buyers", "suppliers", "award_cents", "valid_amounts", "reported_offers",
               "single_offers", "mean_offers", "explicit_departments"]
    summary = dict(zip(columns, overview))
    summary["median_offers"] = statistics.median(r[0] for r in db.execute(
        "SELECT offers FROM annual_awards WHERE offers IS NOT NULL"))
    summary["offer_reporting_rate"] = summary["reported_offers"] / summary["awards"]
    summary["single_offer_rate"] = summary["single_offers"] / summary["reported_offers"]
    summary["offers_at_least_100"] = len(extremes)
    summary["mean_offers_below_100"] = db.execute("SELECT AVG(offers) FROM annual_awards WHERE offers < 100").fetchone()[0]
    summary["sha256"] = fingerprint
    sensitivity = {}
    for scenario in SCENARIOS:
        values = [r[0] for r in db.execute("SELECT SUM(cents) FROM allocation WHERE scenario=? GROUP BY supplier", (scenario,))]
        result = shares(values)
        sensitivity[scenario] = dict(zip(("attributed_cents", "largest_share", "top_five_share", "hhi"), result))
        sensitivity[scenario]["value_coverage"] = result[0] / summary["award_cents"]
        assert result[0] <= summary["award_cents"]
    summary["allocation"] = sensitivity
    sections = {}
    for name, expression in {
        "month": "substr(day,1,7)", "category": "substr(cpv,1,2)", "cpv": "cpv",
        "procedure": "procedure", "department": "department"
    }.items():
        sections[name] = fetch(db, f"""SELECT {expression} segment, COUNT(*) awards,
            SUM(amount) award_cents, COUNT(offers) offers_reported,
            SUM(offers=1) single_offers, ROUND(AVG(offers),2) mean_offers,
            ROUND(100.0*COUNT(offers)/COUNT(*),2) reporting_pct,
            ROUND(100.0*SUM(offers=1)/NULLIF(COUNT(offers),0),2) single_offer_pct
            FROM annual_awards WHERE {expression} IS NOT NULL GROUP BY 1 ORDER BY 3 DESC, 1""")
    sections["buyer_dependency"] = fetch(db, """WITH supplier_value AS (
        SELECT buyer, supplier, SUM(cents) value FROM allocation WHERE scenario='equal' GROUP BY 1,2
    ), ranked AS (
        SELECT *, SUM(value) OVER(PARTITION BY buyer) covered,
            ROW_NUMBER() OVER(PARTITION BY buyer ORDER BY value DESC,supplier) rank
        FROM supplier_value
    ), buyer_total AS (
        SELECT buyer, SUM(amount) total_cents, COUNT(*) awards FROM annual_awards GROUP BY 1
    )
    SELECT b.buyer, r.supplier, b.awards, b.total_cents, r.covered AS attributed_cents,
           ROUND(100.0*r.value/NULLIF(r.covered,0),2) top_supplier_pct,
           ROUND(100.0*r.covered/NULLIF(b.total_cents,0),2) coverage_pct
    FROM buyer_total b JOIN ranked r ON r.buyer=b.buyer AND rank=1 ORDER BY b.total_cents DESC,b.buyer""")
    sections["suppliers"] = fetch(db, """SELECT supplier, COUNT(*) allocated_awards, SUM(cents) allocated_cents
        FROM allocation WHERE scenario='equal' GROUP BY 1 ORDER BY 3 DESC,1""")
    for name, (headers, rows) in sections.items():
        write_csv(stage / f"{name}.csv", headers, rows)
    write_csv(stage / "high_offers.csv", ["buyer","award","cpv","day","offers","procedure"], extremes)
    (stage / "results.json").write_text(json.dumps({"overview": summary, "quality": dict(quality)}, indent=2), encoding="utf-8")
    from annual_dashboard import render
    (stage / "dashboard.html").write_text(render(summary, quality, sections), encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Analyse the 2025 DECP annual bulk export")
    cli.add_argument("source", type=Path)
    cli.add_argument("--output", type=Path, default=ROOT / "output" / "annual")
    cli.add_argument("--expected-rows", type=int, default=258912)
    args = cli.parse_args()
    build(args.source, args.output, args.expected_rows)
