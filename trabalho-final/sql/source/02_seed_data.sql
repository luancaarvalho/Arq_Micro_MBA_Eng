INSERT INTO customers (name, email)
VALUES 
  ('Alice Silva', 'alice@example.com'),
  ('Bruno Costa', 'bruno@example.com'),
  ('Carla Souza', 'carla@example.com');

INSERT INTO orders (customer_id, amount, status)
VALUES
  (1, 150.00, 'CREATED'),
  (1, 200.50, 'PAID'),
  (2, 99.90, 'CREATED'),
  (3, 300.00, 'CANCELLED');
