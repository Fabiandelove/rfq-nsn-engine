CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE parts (
    id SERIAL PRIMARY KEY,
    nsn VARCHAR(20),
    mpn VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    unit VARCHAR(20) DEFAULT 'EA',
    embedding vector(1536)
);

CREATE TABLE part_equivalents (
    id SERIAL PRIMARY KEY,
    part_id INT REFERENCES parts(id) ON DELETE CASCADE,
    equivalent_mpn VARCHAR(100) NOT NULL,
    notes TEXT
);

CREATE TABLE suppliers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(150),
    lead_time_days INT
);

CREATE TABLE rfqs (
    id SERIAL PRIMARY KEY,
    source_raw TEXT,
    status VARCHAR(30) DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE historical_quotes (
    id SERIAL PRIMARY KEY,
    part_id INT REFERENCES parts(id) ON DELETE CASCADE,
    supplier_id INT REFERENCES suppliers(id) ON DELETE SET NULL,
    qty INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    quoted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
