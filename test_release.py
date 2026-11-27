import csv
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from annual import build
from release_support import FIELDS, current, fingerprint, monetary, validate_package


class ReleaseTests(unittest.TestCase):
    def test_money(self):
        for raw, expected in [("0.005", (1,"rounded_subcent")), ("0.004", (None,"rounds_to_zero")),
                              ("NaN",(None,"invalid_amount")), ("1e100",(None,"amount_overflow")),
                              ("92233720368547758.07",(2**63-1,None)),
                              ("92233720368547758.075",(None,"amount_overflow"))]:
            self.assertEqual(monetary(raw), expected)

    def test_full_package_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "fixture.csv"
            dest = root / "output"
            common = dict.fromkeys(FIELDS, "")
            common.update(id="A", acheteur_id="01234567890001", codecpv="12345678-9",
                          datenotification="2025-01-03", montant="100", offresrecues="1",
                          titulaire_id_1="123456789", titulaire_typeidentifiant_1="SIREN",
                          titulaire_id_2="987654321", titulaire_typeidentifiant_2="SIREN")
            reversed_order = dict(common, titulaire_id_1="987654321", titulaire_id_2="123456789")
            rows = [common, reversed_order,
                    dict(common, id="B", offresrecues="100", titulaire_id_2=""),
                    dict(common, id="C", acheteur_id="98765432100001", offresrecues="CDL",
                         titulaire_id_1="foreign", titulaire_typeidentifiant_1="HORS-UE"),
                    dict(common, id="D"), dict(common, id="D", montant="120")]
            with source.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, sorted(FIELDS), delimiter=";")
                writer.writeheader()
                writer.writerows(rows)
                stream.write("bad;row\n")
            metadata = root / "metadata.json"
            metadata.write_text(json.dumps(dict(rows=7, bytes=source.stat().st_size,
                sha256=fingerprint(source), year=2025, filter=["2025-01-01","2026-01-01"],
                source="synthetic", retrieved="2026-11-27")), encoding="utf-8")
            package = build(source, dest, metadata=metadata)
            self.assertEqual(current(dest), package)
            summary = json.loads((package / "results.json").read_text())["overview"]
            self.assertEqual((summary["awards"],summary["award_cents"],summary["reported_offers"]), (3,30000,2))
            self.assertEqual((summary["median_offers"],summary["single_offer_rate"]), (50.5,.5))
            self.assertEqual(summary["allocation"]["equal"]["hhi"],6250)
            for scenario in ("first","matched_equal"):
                self.assertEqual(summary["allocation"][scenario]["attributed_cents"],10000)
                self.assertEqual(summary["allocation"][scenario]["hhi"],10000)
            self.assertIn("offers_equal_eur", (package/"high_offers.csv").read_text())
            self.assertIn("malformed_field_count", (package/"rejections.csv").read_text())
            self.assertIn("amount,10000,12000", (package/"conflicts.csv").read_text())
            self.assertIn("Mean below 100: 1.00", (package/"dashboard.html").read_text(encoding="utf-8"))
            with closing(sqlite3.connect(package/"annual.sqlite")) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM annual_awards").fetchone(),(3,))
            with (package/"buyer_dependency.csv").open(newline="") as stream:
                buyers = {r["buyer"]:r for r in csv.DictReader(stream)}
            absent = buyers["98765432100001"]
            self.assertEqual((absent["coverage_pct"], absent["top_supplier_pct"]), ("0.0",""))
            with patch("release_support.os.replace", side_effect=OSError("interrupted")):
                with self.assertRaisesRegex(OSError,"interrupted"):
                    build(source, dest, 7)
            self.assertEqual(current(dest), package)
            source.write_text("bad,header\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                build(source,dest,metadata=metadata)
            with self.assertRaisesRegex(ValueError,"CSV header"):
                build(source,dest,0)
            (package/"results.json").write_text("tampered",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"mismatch"):
                validate_package(package)

    def test_empty_cohort(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source=root/"empty.csv"
            source.write_text(";".join(sorted(FIELDS))+"\n",encoding="utf-8")
            output=build(source,root/"output",0)
            data=json.loads((output/"results.json").read_text())["overview"]
            self.assertEqual(data["awards"],0)
            self.assertIsNone(data["award_cents"])
            self.assertIsNone(data["single_offer_rate"])
            self.assertIsNone(data["allocation"]["equal"]["hhi"])
