-- Sem FKs entre as três entidades: as capturas são paralelas e não têm ordem
-- garantida. A integridade é conferida pela task de consolidação.
CREATE TABLE users (
    id INTEGER PRIMARY KEY, username TEXT NOT NULL, email TEXT NOT NULL,
    firstname TEXT, lastname TEXT, phone TEXT, city TEXT, street TEXT,
    number INTEGER, zipcode TEXT,
    captured_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, price NUMERIC(12,2) NOT NULL,
    category TEXT, description TEXT, image TEXT,
    rating_rate NUMERIC(3,2), rating_count INTEGER,
    captured_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE carts (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, cart_date TIMESTAMPTZ NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE cart_items (
    cart_id INTEGER NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL, quantity INTEGER NOT NULL,
    PRIMARY KEY (cart_id, product_id)
);
CREATE TABLE pipeline_runs (
    run_id TEXT PRIMARY KEY, users_count INTEGER, products_count INTEGER,
    carts_count INTEGER, orphan_items INTEGER, total_sales NUMERIC(14,2),
    finished_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
