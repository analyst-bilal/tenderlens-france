"""Transparent exclusions and concentration sensitivity extracts."""
from collections import Counter, defaultdict

from annual import fetch, shares, write_csv

NAMES = ("date", "amount", "offers", "procedure", "department", "suppliers", "unsupported_supplier")


def audit_exports(db, stage, groups, audit):
    conflicts = []
    categories = Counter()
    category_conflicts = Counter()
    for key, signatures in groups.items():
        category = key[2][:2]
        categories[category] += 1
        if len(signatures) < 2:
            continue
        category_conflicts[category] += 1
        fields = "|".join(name for i, name in enumerate(NAMES) if len({s[i] for s in signatures}) > 1)
        amounts = [s[1] for s in signatures if s[1] is not None]
        conflicts.append((*key, len(signatures), fields, min(amounts, default=None), max(amounts, default=None)))
    write_csv(stage / "conflicts.csv", ["buyer","award","cpv","signatures","fields","min_cents","max_cents"], conflicts)
    write_csv(stage / "conflict_categories.csv", ["cpv_division","valid_keys","excluded_keys","exclusion_rate"],
              [(c,n,category_conflicts[c],category_conflicts[c]/n) for c,n in sorted(categories.items())])
    write_csv(stage / "rejections.csv", ["physical_end_line","reason"], audit["rejections"])
    db.execute("CREATE TEMP TABLE framework (buyer,award,cpv,PRIMARY KEY(buyer,award,cpv))")
    db.executemany("INSERT INTO framework VALUES (?,?,?)", audit["frameworks"])
    columns, multi = fetch(db, """SELECT buyer,award,COUNT(*) cpvs,SUM(amount) reported_cents,
        MAX(amount) max_amount_cents FROM annual_awards GROUP BY buyer,award HAVING COUNT(*)>1
        ORDER BY reported_cents DESC,buyer,award""")
    write_csv(stage / "multi_cpv.csv", columns, multi)
    columns, repeated = fetch(db, """SELECT buyer,substr(day,1,7) month,amount repeated_cents,
        COUNT(*) award_keys,COUNT(DISTINCT award) distinct_award_ids
        FROM annual_awards JOIN framework USING(buyer,award,cpv) WHERE amount>=10000000000
        GROUP BY 1,2,3 HAVING COUNT(DISTINCT award)>1 ORDER BY 3 DESC,1,2""")
    write_csv(stage / "repeated_frameworks.csv", columns, repeated)
    framework = db.execute("""SELECT COUNT(*),SUM(amount) FROM annual_awards
        JOIN framework USING(buyer,award,cpv)""").fetchone()
    non_framework = db.execute("""SELECT COUNT(*),SUM(amount) FROM annual_awards AS a
        WHERE NOT EXISTS (SELECT 1 FROM framework f WHERE (f.buyer,f.award,f.cpv)=(a.buyer,a.award,a.cpv))""").fetchone()
    supplier_values = [r[0] for r in db.execute("""SELECT SUM(cents) FROM allocation a WHERE scenario='equal'
        AND NOT EXISTS (SELECT 1 FROM framework f WHERE (f.buyer,f.award,f.cpv)=(a.buyer,a.award,a.cpv))
        GROUP BY supplier""")]
    _, _, _, non_framework_hhi = shares(supplier_values)
    columns, buyer_cpv = fetch(db, """WITH totals AS (
        SELECT buyer,cpv,COUNT(*) awards,SUM(amount) reported_cents FROM annual_awards GROUP BY 1,2
    ), values_by_supplier AS (
        SELECT buyer,cpv,supplier,SUM(cents) value FROM allocation WHERE scenario='equal' AND cents>0 GROUP BY 1,2,3
    ), concentration AS (
        SELECT buyer,cpv, SUM(value) attributed_cents, SUM(1.0*value*value) squares,
        MAX(value) largest,COUNT(*) suppliers FROM values_by_supplier GROUP BY 1,2
    )
    SELECT t.*, COALESCE(c.attributed_cents,0) attributed_cents,
        1.0*COALESCE(c.attributed_cents,0)/NULLIF(t.reported_cents,0) coverage,
        COALESCE(c.suppliers,0) suppliers,
        1.0*c.largest/NULLIF(c.attributed_cents,0) dependency,
        10000.0*c.squares/NULLIF(1.0*c.attributed_cents*c.attributed_cents,0) hhi,
        CASE WHEN awards<5 THEN 'fewer_than_5_awards' ELSE '5_or_more_awards' END sample_flag
    FROM totals t LEFT JOIN concentration c USING(buyer,cpv) ORDER BY reported_cents DESC,buyer,cpv""")
    write_csv(stage / "buyer_cpv.csv", columns, buyer_cpv)
    return {"conflict_min_cents_sum": sum(x[5] or 0 for x in conflicts),
            "conflict_max_cents_sum": sum(x[6] or 0 for x in conflicts),
            "multi_cpv_groups": len(multi),
            "multi_cpv_sum_minus_max_cents": sum(x[3]-x[4] for x in multi if x[3] is not None),
            "repeated_large_framework_groups": len(repeated),
            "repeated_framework_group_excess_cents": sum((x[3]-1)*x[2] for x in repeated),
            "framework_keys": framework[0], "framework_cents": framework[1],
            "excluding_framework_keys": non_framework[0], "excluding_framework_cents": non_framework[1],
            "excluding_framework_hhi": non_framework_hhi, "buyer_cpv_groups": len(buyer_cpv)}
