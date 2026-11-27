import csv
import tempfile
import unittest
from pathlib import Path

from annual import allocation, ingest, normalize, shares


class AnnualTests(unittest.TestCase):
    def row(self):
        return dict(acheteur_id="01234567890001", id="A", codecpv="12345678-9",
                    datenotification="2025-01-03", montant="10.01", offresrecues="MQ NC",
                    titulaire_id_1="12345678900001", titulaire_typeidentifiant_1="SIRET",
                    titulaire_id_2="12345678900002", titulaire_typeidentifiant_2="SIRET",
                    titulaire_id_3="987654321", titulaire_typeidentifiant_3="SIREN",
                    lieuexecution_code="75001", lieuexecution_typecode="Code postal",
                    procedure="Open", idmodification="CDL", techniques="", idaccordcadre="")

    def test_missing_offers_supplier_rollup_and_explicit_geography(self):
        _, base, order = normalize(self.row())
        self.assertIsNone(base[2])
        self.assertIsNone(base[4])
        self.assertEqual(order, ("123456789", "987654321"))

    def test_joint_award_allocations_reconcile(self):
        ids = ("1", "2")
        self.assertEqual(allocation(1001, ids, ids, "equal"), [("1", 501), ("2", 500)])
        self.assertEqual(allocation(1001, ids, ("2", "1"), "first"), [("2", 1001)])
        self.assertEqual(allocation(1001, ids, ids, "sole"), [])
        self.assertEqual(shares([50, 50]), (100, .5, 1, 5000))

    def test_modification_amount_is_not_counted_and_conflict_is_detected(self):
        row = self.row()
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "sample.csv"
            with file.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=[*row, "montantmodification"], delimiter=";")
                writer.writeheader()
                writer.writerow(row)
                writer.writerow(dict(row, idmodification="M1", montantmodification="4"))
                writer.writerow(dict(row, montant="12", offresrecues="201"))
            groups, quality, extremes = ingest(file)
        self.assertEqual(len(next(iter(groups.values()))), 2)
        self.assertEqual(quality["repeated_analytical_rows"], 1)
        self.assertEqual(quality["conflicting_keys_excluded"], 1)
        self.assertFalse(extremes)

    def test_unsupported_supplier_is_flagged(self):
        _, base, _ = normalize(dict(self.row(), titulaire_id_3="DE123", titulaire_typeidentifiant_3="TVA"))
        self.assertTrue(base[6])


if __name__ == "__main__":
    unittest.main()
