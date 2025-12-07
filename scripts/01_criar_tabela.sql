
CREATE TABLE nike_products (
    product_code VARCHAR PRIMARY KEY,
    title TEXT,
    subtitle TEXT,
    product_type TEXT,
    color_description TEXT,
    created_at TIMESTAMP,
    current_price NUMERIC,
    discount_amount NUMERIC,
    discount_percent NUMERIC,
    original_price NUMERIC,
    price NUMERIC,
    price_display TEXT,
    image_url TEXT,
    product_url TEXT,
    source_url TEXT,
    messaging TEXT,
    promo_display TEXT,
    promo_message TEXT,
    group_key TEXT,
    target TEXT,
    badge TEXT
);

