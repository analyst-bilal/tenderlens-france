"""Independently reconcile published outputs against the SQLite award grain."""
import csv
import json
import math
import sqlite3
import statistics
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

from release_support import current


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify(root):
    package = current(root)
    result = json.loads((package/"results.json").read_text(encoding="utf-8"))["overview"]
    with closing(sqlite3.connect(package/"annual.sqlite")) as db:
        awards = {}
        offers = []
        for buyer, award, cpv, amount, count in db.execute("SELECT buyer,award,cpv,amount,offers FROM annual_awards"):
            awards[buyer,award,cpv] = amount
            if count is not None:
                offers.append(count)
        require(len(awards)==result["awards"],"Award count mismatch")
        require(len({key[0] for key in awards})==result["buyers"],"Buyer count mismatch")
        require((sum(v for v in awards.values() if v is not None) if result["valid_amounts"] else None)
                ==result["award_cents"],"Award amount mismatch")
        require(len(offers)==result["reported_offers"] and offers.count(1)==result["single_offers"],
                "Offer counts mismatch")
        require((statistics.median(offers) if offers else None)==result["median_offers"],"Median mismatch")
        require(math.isclose(len(offers)/len(awards),result["offer_reporting_rate"]),"Coverage mismatch")
        require(math.isclose(offers.count(1)/len(offers),result["single_offer_rate"]),"Single-offer rate mismatch")
        require(math.isclose(statistics.mean(offers),result["mean_offers"]),"Mean mismatch")
        require(math.isclose(statistics.mean(o for o in offers if o<100),result["mean_offers_below_100"]),
                "Restricted mean mismatch")
        cohorts = {}
        for scenario, metrics in result["allocation"].items():
            by_key = Counter()
            by_supplier = Counter()
            for buyer, award, cpv, supplier, cents in db.execute(
                "SELECT buyer,award,cpv,supplier,cents FROM allocation WHERE scenario=?", (scenario,)):
                by_key[buyer,award,cpv] += cents
                by_supplier[supplier] += cents
            require(all(awards[key]==value for key,value in by_key.items()),f"Award mismatch: {scenario}")
            total = sum(by_supplier.values())
            require(total==metrics["attributed_cents"],f"Allocation mismatch: {scenario}")
            if total:
                require(math.isclose(sum((v/total)**2 for v in by_supplier.values())*10000,metrics["hhi"]),
                        f"HHI mismatch: {scenario}")
            cohorts[scenario] = by_key.keys()
            ranked = sorted(by_supplier.values(),reverse=True)
            if total:
                require(math.isclose(ranked[0]/total,metrics["largest_share"]),"Largest share mismatch")
                require(math.isclose(sum(ranked[:5])/total,metrics["top_five_share"]),"Top-five share mismatch")
        require(cohorts["matched_equal"]==cohorts["first"],"Equal and first used different keys")
    for name in ("month","category","cpv","procedure"):
        with (package/f"{name}.csv").open(encoding="utf-8",newline="") as stream:
            rows=list(csv.DictReader(stream))
        require(sum(int(r["awards"]) for r in rows)==result["awards"],f"Count mismatch: {name}")
        require(sum(int(r["award_cents"] or 0) for r in rows)==(result["award_cents"] or 0),f"Value mismatch: {name}")
    page=(package/"dashboard.html").read_text(encoding="utf-8")
    for value in (f'{result["awards"]:,}',f'{result["buyers"]:,}',
                  f'{result["offer_reporting_rate"]:.1%}',f'{result["single_offer_rate"]:.1%}',
                  f'{result["allocation"]["equal"]["hhi"]:,.2f}',f'{result["mean_offers_below_100"]:.2f}'):
        require(value in page,f"Dashboard figure absent: {value}")
    print("PASS: manifest, SQLite key totals, allocations, matched keys, HHI, offer counts, CSVs and HTML")


if __name__=="__main__":
    verify(Path(sys.argv[1]))
