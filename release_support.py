"""Source validation and atomic publication for annual releases."""
import csv
import hashlib
import json
import os
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path
from uuid import uuid4

MAX_CENTS = 2**63 - 1
FIELDS = set("""acheteur_id id codecpv datenotification montant offresrecues procedure
lieuexecution_code lieuexecution_typecode idmodification techniques idaccordcadre
titulaire_id_1 titulaire_id_2 titulaire_id_3 titulaire_typeidentifiant_1
titulaire_typeidentifiant_2 titulaire_typeidentifiant_3""".split())


def monetary(value):
    raw = value.strip()
    if raw in {"", "CDL", "MQ NC", "Sans objet"}:
        return None, "missing_amount"
    if len(raw) > 100 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?", raw):
        return None, "invalid_amount"
    try:
        amount = Decimal(raw)
        if amount <= 0:
            return None, "nonpositive_amount"
        if amount.adjusted() > 16:
            return None, "amount_overflow"
        if amount < Decimal("0.005"):
            return None, "rounds_to_zero"
        with localcontext() as context:
            context.prec = 120
            scaled = amount * 100
            rounded = int(scaled.to_integral_value(rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None, "invalid_amount"
    if rounded > MAX_CENTS:
        return None, "amount_overflow"
    return rounded, "rounded_subcent" if scaled != rounded else None


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def snapshot(path, metadata):
    info = json.loads(metadata.read_text(encoding="utf-8"))
    if (type(info.get("rows")) is not int or info["rows"] < 0
            or type(info.get("bytes")) is not int or info["bytes"] < 0
            or not re.fullmatch("[a-f0-9]{64}", info.get("sha256", ""))
            or info.get("year") != 2025
            or info.get("filter") != ["2025-01-01", "2026-01-01"]
            or not info.get("source") or not info.get("retrieved")):
        raise ValueError("Invalid snapshot metadata")
    if path.stat().st_size != info["bytes"] or fingerprint(path) != info["sha256"]:
        raise ValueError("Snapshot size or SHA-256 mismatch")
    return info


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=";", strict=True)
        header = next(reader, [])
        if len(header) != len(set(header)) or not FIELDS <= set(header):
            raise ValueError("Invalid semicolon CSV header; missing: " + ", ".join(sorted(FIELDS - set(header))))
        try:
            for row in reader:
                yield reader.line_num, dict(zip(header, row)) if len(row) == len(header) else None
        except csv.Error as error:
            raise ValueError(f"Malformed CSV quoting at physical line {reader.line_num}") from error


def validate_package(path):
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    files = manifest["files"]
    actual = {item.name for item in path.iterdir() if item.is_file()} - {"manifest.json"}
    if manifest["format"] != 1 or not {"annual.sqlite", "results.json", "dashboard.html"} <= set(files) or actual != set(files):
        raise ValueError("Invalid package manifest")
    for name, expected in files.items():
        item = path / name
        if item.stat().st_size != expected["bytes"] or fingerprint(item) != expected["sha256"]:
            raise ValueError(f"Package hash or size mismatch: {name}")
    return manifest


def publish(stage, output, source):
    version = "v1-" + source["sha256"][:12] + "-" + uuid4().hex
    manifest = {"format": 1, "snapshot": source, "files": {
        p.name: {"bytes": p.stat().st_size, "sha256": fingerprint(p)} for p in sorted(stage.iterdir())
    }}
    (stage / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    validate_package(stage)
    target = output / version
    stage.rename(target)
    pointer = output / (".current-" + uuid4().hex)
    pointer.write_text(version + "\n", encoding="utf-8")
    os.replace(pointer, output / "CURRENT")
    return target


def current(output):
    version = (output / "CURRENT").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"v1-[a-f0-9]{12}-[a-f0-9]{32}", version):
        raise ValueError("Invalid CURRENT pointer")
    target = output / version
    validate_package(target)
    return target
