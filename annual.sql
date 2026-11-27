CREATE TABLE annual_awards (
    buyer TEXT NOT NULL, award TEXT NOT NULL, cpv TEXT NOT NULL, day TEXT NOT NULL,
    amount INTEGER CHECK(amount > 0), offers INTEGER CHECK(offers > 0),
    procedure TEXT NOT NULL, department TEXT,
    PRIMARY KEY (buyer, award, cpv)
);
CREATE TABLE annual_suppliers (
    buyer TEXT NOT NULL, award TEXT NOT NULL, cpv TEXT NOT NULL, supplier TEXT NOT NULL,
    PRIMARY KEY (buyer, award, cpv, supplier),
    FOREIGN KEY (buyer, award, cpv) REFERENCES annual_awards
);
CREATE TABLE allocation (
    scenario TEXT NOT NULL CHECK(scenario IN ('equal','matched_equal','first','sole')),
    buyer TEXT NOT NULL, award TEXT NOT NULL, cpv TEXT NOT NULL, supplier TEXT NOT NULL,
    cents INTEGER NOT NULL CHECK(cents >= 0),
    PRIMARY KEY (scenario, buyer, award, cpv, supplier),
    FOREIGN KEY (buyer, award, cpv, supplier) REFERENCES annual_suppliers
);
