"""Build a local analytical database from a Ministry DECP API extract."""
import argparse
import csv
import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
REQUIRED = {"id", "acheteur_id", "codecpv", "datenotification", "montant", "offresrecues"}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".json":
            rows = json.load(stream)["results"]
            if not rows or not REQUIRED <= rows[0].keys():
                raise ValueError("Empty or unsupported DECP API response")
            yield from rows
        else:
            reader = csv.DictReader(stream)
            if not REQUIRED <= set(reader.fieldnames or []):
                raise ValueError("Use DECP API field names in the CSV header")
            yield from reader


def cents(value):
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount <= 0:
        return None
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def supplier_ids(row):
    suppliers = set()
    for index in range(1, 4):
        value = str(row.get(f"titulaire_id_{index}") or "").strip()
        kind = str(row.get(f"titulaire_typeidentifiant_{index}") or "").upper()
        if kind == "SIRET" and re.fullmatch(r"[0-9]{14}", value):
            suppliers.add(value[:9])
        elif kind == "SIREN" and re.fullmatch(r"[0-9]{9}", value):
            suppliers.add(value)
        elif value and value not in {"CDL", "MQ NC", "Sans objet"}:
            return []
    return sorted(suppliers)


def build(source, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as staging:
        work = Path(staging)
        with closing(sqlite3.connect(work / "tenderlens.sqlite")) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript((ROOT / "analysis.sql").read_text(encoding="utf-8"))
            loaded = {}
            for row in read_rows(source):
                key = tuple(str(row.get(field) or "").strip()
                            for field in ("acheteur_id", "id", "codecpv"))
                if not all(key):
                    raise ValueError(f"Missing award key: {key}")
                notification = date.fromisoformat(row["datenotification"]).isoformat()
                amount = cents(row["montant"])
                offers = str(row["offresrecues"]).strip()
                offers = int(offers) if re.fullmatch(r"[0-9]+", offers) and int(offers) > 0 else None
                award = (*key, notification, amount, offers, row.get("source") or "")
                suppliers = supplier_ids(row)
                payload = award, suppliers
                if key in loaded:
                    if loaded[key] != payload:
                        raise ValueError(f"Conflicting records for {key}")
                    continue
                loaded[key] = payload
                db.execute("INSERT INTO awards VALUES (?, ?, ?, ?, ?, ?, ?)", award)
                if suppliers:
                    share, remainder = divmod(amount or 0, len(suppliers))
                    db.executemany("INSERT INTO award_suppliers VALUES (?, ?, ?, ?, ?)", [
                        (*key, supplier, share + (index < remainder) if amount else None)
                        for index, supplier in enumerate(suppliers)
                    ])
            if not loaded:
                raise ValueError("No award records")
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise RuntimeError("SQLite integrity check failed")
            for table in ("awards", "award_suppliers", "supplier_metrics", "metrics"):
                cursor = db.execute(f"SELECT * FROM {table} ORDER BY 1, 2")
                with (work / f"{table}.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow([column[0] for column in cursor.description])
                    writer.writerows(cursor)
        for item in work.iterdir():
            item.replace(output / item.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/decp-pilot.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    build(args.input, args.output)
