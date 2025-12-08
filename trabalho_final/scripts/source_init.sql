CREATE TABLE IF NOT EXISTS customers (
    id              SERIAL PRIMARY KEY,
    external_id     VARCHAR(200) NOT NULL UNIQUE,

    age             INTEGER,
    job             VARCHAR(50),
    marital         VARCHAR(20),
    education       VARCHAR(40),
    default_status  VARCHAR(10),
    housing         VARCHAR(10),
    loan            VARCHAR(10),
    contact         VARCHAR(20),
    month           VARCHAR(10),
    day_of_week     VARCHAR(10),
    duration        INTEGER,
    campaign        INTEGER,
    pdays           INTEGER,
    previous        INTEGER,
    poutcome        VARCHAR(20),
    emp_var_rate    DOUBLE PRECISION,
    cons_price_idx  DOUBLE PRECISION,
    cons_conf_idx   DOUBLE PRECISION,
    euribor3m       DOUBLE PRECISION,
    nr_employed     DOUBLE PRECISION,
    y               INTEGER,

    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_customers_external_id ON customers (external_id);
CREATE INDEX IF NOT EXISTS idx_customers_job         ON customers (job);
CREATE INDEX IF NOT EXISTS idx_customers_marital     ON customers (marital);
CREATE INDEX IF NOT EXISTS idx_customers_y           ON customers (y);

-- Pequena carga inicial, apenas para gerar snapshot do Debezium
INSERT INTO customers (
    external_id, age, job, marital, education, default_status,
    housing, loan, contact, month, day_of_week, duration,
    campaign, pdays, previous, poutcome, emp_var_rate,
    cons_price_idx, cons_conf_idx, euribor3m, nr_employed, y
)
VALUES
  ('seed-1', 40, 'management', 'married', 'university.degree', 'no',
   'yes', 'no', 'cellular', 'jan', 'mon', 120,
   1, 999, 0, 'nonexistent', 1.1, 93.5, -36.4, 4.50, 5195.0, 1),
  ('seed-2', 32, 'technician', 'single', 'high.school', 'no',
   'no', 'no', 'cellular', 'feb', 'tue', 90,
   2, 999, 0, 'nonexistent', -1.8, 92.0, -40.0, 1.20, 5076.0, 0)
ON CONFLICT (external_id) DO NOTHING;
