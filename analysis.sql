CREATE TABLE awards (
    buyer_id TEXT NOT NULL, award_id TEXT NOT NULL, cpv TEXT NOT NULL,
    notification_date TEXT NOT NULL, award_cents INTEGER, offers INTEGER,
    source TEXT NOT NULL, PRIMARY KEY (buyer_id, award_id, cpv)
);
CREATE TABLE award_suppliers (
    buyer_id TEXT NOT NULL, award_id TEXT NOT NULL, cpv TEXT NOT NULL,
    supplier_id TEXT NOT NULL, allocated_cents INTEGER,
    PRIMARY KEY (buyer_id, award_id, cpv, supplier_id),
    FOREIGN KEY (buyer_id, award_id, cpv) REFERENCES awards
);
CREATE VIEW supplier_metrics AS
SELECT supplier_id, COUNT(*) AS award_count, SUM(allocated_cents) AS allocated_cents,
       1.0 * SUM(allocated_cents) /
           NULLIF((SELECT SUM(allocated_cents) FROM award_suppliers), 0) AS value_share
FROM award_suppliers GROUP BY supplier_id;
CREATE VIEW metrics AS
SELECT COUNT(*) AS awards, COUNT(DISTINCT buyer_id) AS buyers,
       SUM(award_cents) AS award_cents, COUNT(offers) AS awards_with_offers,
       SUM(CASE WHEN offers = 1 THEN 1 ELSE 0 END) AS single_offer_awards,
       1.0 * SUM(CASE WHEN offers = 1 THEN 1 ELSE 0 END) /
           NULLIF(COUNT(offers), 0) AS single_offer_rate,
       AVG(offers) AS average_offers,
       (SELECT COUNT(*) FROM supplier_metrics) AS suppliers,
       (SELECT SUM(allocated_cents) FROM supplier_metrics) AS allocated_cents,
       (SELECT MAX(value_share) FROM supplier_metrics) AS top_supplier_share,
       (SELECT 10000 * SUM(value_share * value_share) FROM supplier_metrics) AS hhi
FROM awards;
