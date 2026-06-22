-- Run this once to set up the database:
--   mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS kartify_db;
USE kartify_db;

CREATE TABLE IF NOT EXISTS user (
    email VARCHAR(150) PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(100),
    price DECIMAL(10, 2) NOT NULL,
    stock INT DEFAULT 0,
    image_url VARCHAR(255),
    UNIQUE KEY unique_name (name)
);

CREATE TABLE IF NOT EXISTS cart (
    cart_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150),
    product VARCHAR(150),
    price DECIMAL(10, 2),
    quantity INT DEFAULT 1,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email) REFERENCES user(email) ON DELETE CASCADE
);

-- status values: Placed, Shipped, Delivered, Cancelled, Replacement Requested
CREATE TABLE IF NOT EXISTS orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150),
    product VARCHAR(150),
    quantity INT DEFAULT 1,
    price DECIMAL(10, 2),
    status VARCHAR(50) DEFAULT 'Placed',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    shipped_date TIMESTAMP NULL,
    delivered_date TIMESTAMP NULL,
    FOREIGN KEY (email) REFERENCES user(email) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150),
    product VARCHAR(150),
    rating INT NOT NULL,
    comment TEXT,
    review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email) REFERENCES user(email) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150),
    complaint TEXT,
    ai_response TEXT,
    complaint_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email) REFERENCES user(email) ON DELETE CASCADE
);

-- Sample products so the catalog isn't empty on first run
INSERT INTO products (name, category, price, stock, image_url) VALUES
('iPhone 15', 'Phone', 79999, 12, 'https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=400'),
('Samsung Galaxy S24', 'Phone', 59999, 18, 'https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?w=400'),
('Dell Inspiron 15', 'Laptop', 55000, 9, 'https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400'),
('HP Pavilion 14', 'Laptop', 45000, 14, 'https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?w=400'),
('Sony WH-CH520', 'Headphones', 3999, 30, 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400'),
('boAt Rockerz 450', 'Headphones', 1499, 40, 'https://images.unsplash.com/photo-1583394838336-acd977736f90?w=400'),
('Apple 20W Charger', 'Charger', 1999, 60, 'https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400')
ON DUPLICATE KEY UPDATE name = name;
