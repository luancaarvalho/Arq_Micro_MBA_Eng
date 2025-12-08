-- INSERT
INSERT INTO orders (customer_id, amount, status)
VALUES (2, 180.00, 'CREATED');

-- UPDATE
UPDATE orders
SET status = 'PAID',
    updated_at = NOW()
WHERE id = 1;

-- DELETE
DELETE FROM orders
WHERE id = 4;  -- por exemplo, o CANCELLED