

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) UNIQUE NOT NULL,
    category VARCHAR(100),
    department VARCHAR(100),
    price NUMERIC(10, 2),
    description TEXT
);

CREATE TABLE IF NOT EXISTS cart (
    cart_id SERIAL PRIMARY KEY,
    email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
    product VARCHAR(200),
    price NUMERIC(10, 2),
    quantity INT DEFAULT 1,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    order_id SERIAL PRIMARY KEY,
    email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
    product VARCHAR(200),
    quantity INT DEFAULT 1,
    price NUMERIC(10, 2),
    status VARCHAR(50) DEFAULT 'Placed',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    shipped_date TIMESTAMP,
    delivered_date TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id SERIAL PRIMARY KEY,
    email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
    product VARCHAR(200),
    rating INT CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id SERIAL PRIMARY KEY,
    email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
    complaint TEXT,
    ai_response TEXT,
    complaint_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);