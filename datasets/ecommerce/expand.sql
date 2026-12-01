BEGIN;
INSERT INTO commerce.customers (id, email, segment)
SELECT 1000 + n, 'demo-' || n || '@example.invalid',
       (ARRAY['consumer','business','wholesale'])[1 + n % 3]
FROM generate_series(1, 120) AS n
ON CONFLICT (id) DO NOTHING;

INSERT INTO commerce.orders (id, customer_id, ordered_on, channel, status)
SELECT 1000 + n, 1001 + n % 120,
       CASE WHEN n <= 300 THEN DATE '2026-01-01' + (n - 1) % 270
            ELSE DATE '2026-11-02' + (n - 301) % 29 END,
       (ARRAY['web','store','marketplace'])[1 + n % 3],
       CASE WHEN n % 11 = 0 THEN 'cancelled' WHEN n % 13 = 0 THEN 'pending'
            ELSE 'completed' END
FROM generate_series(1, 450) AS n
ON CONFLICT (id) DO NOTHING;

INSERT INTO commerce.order_items (id, order_id, quantity, unit_price)
SELECT 1000 + 2*n + line, 1000+n, 1 + (n+line) % 4,
       (500 + ((n*137 + line*589) % 14500)) / 100.0
FROM generate_series(1, 450) AS n CROSS JOIN generate_series(0, 1) AS line
ON CONFLICT (id) DO NOTHING;

INSERT INTO commerce.refunds (id, order_id, amount)
SELECT o.id, o.id, 3 + (o.id % 17)
FROM commerce.orders AS o
WHERE o.id BETWEEN 1001 AND 1450 AND o.status = 'completed' AND o.id % 9 = 0
ON CONFLICT (id) DO NOTHING;

CREATE OR REPLACE VIEW analytics.orders AS
SELECT o.id AS order_id, o.ordered_on, o.channel, c.segment, o.status,
       coalesce(i.units, 0) AS units, coalesce(i.gross_sales, 0) AS gross_sales,
       coalesce(r.refunded, 0) AS refunded,
       coalesce(i.gross_sales, 0) - coalesce(r.refunded, 0) AS net_revenue
FROM commerce.orders AS o
JOIN commerce.customers AS c ON c.id = o.customer_id
LEFT JOIN (
    SELECT order_id, sum(quantity) AS units, sum(quantity * unit_price) AS gross_sales
    FROM commerce.order_items GROUP BY order_id
) AS i ON i.order_id = o.id
LEFT JOIN (
    SELECT order_id, sum(amount) AS refunded FROM commerce.refunds GROUP BY order_id
) AS r ON r.order_id = o.id;

GRANT SELECT ON analytics.orders TO mantis_reader;
COMMIT;
