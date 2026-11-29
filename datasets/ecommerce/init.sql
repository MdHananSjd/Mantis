BEGIN;

CREATE SCHEMA commerce;
CREATE SCHEMA analytics;

CREATE TABLE commerce.customers (
    id integer PRIMARY KEY,
    email text NOT NULL,
    segment text NOT NULL
);

CREATE TABLE commerce.orders (
    id integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES commerce.customers,
    ordered_on date NOT NULL,
    channel text NOT NULL,
    status text NOT NULL
);

CREATE TABLE commerce.order_items (
    id integer PRIMARY KEY,
    order_id integer NOT NULL REFERENCES commerce.orders,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(12, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE commerce.refunds (
    id integer PRIMARY KEY,
    order_id integer NOT NULL REFERENCES commerce.orders,
    amount numeric(12, 2) NOT NULL CHECK (amount >= 0)
);

INSERT INTO commerce.customers VALUES
    (1, 'one@example.invalid', 'consumer'),
    (2, 'two@example.invalid', 'business');
INSERT INTO commerce.orders VALUES
    (1, 1, '2026-09-30', 'web', 'completed'),
    (2, 1, '2026-10-01', 'web', 'completed'),
    (3, 2, '2026-10-15', 'store', 'completed'),
    (4, 2, '2026-10-31', 'web', 'cancelled'),
    (5, 2, '2026-11-01', 'web', 'completed'),
    (6, 2, '2026-10-31', 'web', 'completed');
INSERT INTO commerce.order_items VALUES
    (1, 1, 1, 12), (2, 2, 2, 20), (3, 2, 1, 10),
    (4, 3, 1, 30), (5, 4, 1, 90), (6, 5, 1, 70), (7, 6, 1, 15);
INSERT INTO commerce.refunds VALUES (1, 2, 5), (2, 2, 3), (3, 3, 10);

CREATE VIEW analytics.completed_orders AS
WITH items AS (
    SELECT order_id, sum(quantity * unit_price) AS gross_sales
    FROM commerce.order_items
    GROUP BY order_id
),
refund_totals AS (
    SELECT order_id, sum(amount) AS refunded
    FROM commerce.refunds
    GROUP BY order_id
)
SELECT orders.ordered_on, orders.channel, customers.segment,
       coalesce(items.gross_sales, 0) AS gross_sales,
       coalesce(items.gross_sales, 0) - coalesce(refund_totals.refunded, 0) AS net_revenue
FROM commerce.orders AS orders
JOIN commerce.customers AS customers ON customers.id = orders.customer_id
LEFT JOIN items ON items.order_id = orders.id
LEFT JOIN refund_totals ON refund_totals.order_id = orders.id
WHERE orders.status = 'completed';

CREATE ROLE mantis_reader LOGIN PASSWORD 'mantis_local_reader';
ALTER ROLE mantis_reader SET default_transaction_read_only = on;
ALTER ROLE mantis_reader SET statement_timeout = '5s';
GRANT USAGE ON SCHEMA analytics TO mantis_reader;
GRANT SELECT ON analytics.completed_orders TO mantis_reader;

COMMIT;
