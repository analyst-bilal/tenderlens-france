import csv
import math
import sqlite3
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import build, supplier_ids

source = Path(__file__).resolve().parent / "data" / "decp-pilot.csv"
values = Counter()
with source.open(encoding="utf-8", newline="") as stream:
    for record in csv.DictReader(stream):
        values[record["titulaire_id_1"][:9]] += int(Decimal(record["montant"]) * 100)
total = sum(values.values())
with TemporaryDirectory() as folder:
    output = Path(folder)
    build(source, output)
    build(source, output)
    with closing(sqlite3.connect(output / "tenderlens.sqlite")) as database:
        assert database.execute("PRAGMA foreign_key_check").fetchall() == []
        metrics = database.execute("SELECT * FROM metrics").fetchone()
    assert metrics[:9] == (25, 16, total, 25, 4, 0.16, 24.24, 23, total)
    assert total == 5198855480
    assert math.isclose(metrics[9], max(values.values()) / total)
    assert math.isclose(metrics[10], 10000 * sum((v / total) ** 2 for v in values.values()))
assert supplier_ids({
    "titulaire_id_1": "81257481200036", "titulaire_typeidentifiant_1": "SIRET",
    "titulaire_id_2": "89245312700037", "titulaire_typeidentifiant_2": "SIRET",
}) == ["812574812", "892453127"]
print("PASS: repeat build, foreign keys, source reconciliation, HHI and supplier normalization")
