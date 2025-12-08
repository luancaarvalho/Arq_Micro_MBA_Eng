-- scripts/source_mutations.sql
-- Mutations manuais para demonstrar UPDATE, INSERT e DELETE

-- UPDATE: alterar algumas colunas do registro seed-1
UPDATE customers
SET
    marital = 'divorced',
    education = 'basic.4y',
    emp_var_rate = emp_var_rate + 0.5,
    euribor3m = euribor3m + 0.2,
    updated_at = NOW()
WHERE external_id = 'seed-1';

-- INSERT: novo cliente manual (não vindo da API)
INSERT INTO customers (
    external_id, age, job, marital, education, default_status,
    housing, loan, contact, month, day_of_week, duration,
    campaign, pdays, previous, poutcome, emp_var_rate,
    cons_price_idx, cons_conf_idx, euribor3m, nr_employed, y
)
VALUES (
    'manual-1', 29, 'services', 'single', 'high.school', 'no',
    'yes', 'no', 'cellular', 'mar', 'wed', 300,
    1, 999, 0, 'nonexistent', -0.5,
    93.1, -40.2, 1.30, 5099.0, 0
)
ON CONFLICT (external_id) DO NOTHING;

-- DELETE: remover seed-2 para gerar evento de delete
DELETE FROM customers
WHERE external_id = 'seed-2';
