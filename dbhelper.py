import os
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

# Demo-only timing for the order tracker (see README).
# In a real store these would flip when a warehouse/courier webhook fires.
SHIP_AFTER = timedelta(minutes=1)
DELIVER_AFTER = timedelta(minutes=3)


class DBHelper:
    def __init__(self):
        self.con = None
        self.cursor = None
        self._connect()

    def _connect(self):
        try:
            self.con = mysql.connector.connect(
                host=os.environ.get("DB_HOST", "localhost"),
                user=os.environ.get("DB_USER", "root"),
                password=os.environ.get("DB_PASSWORD", ""),
                database=os.environ.get("DB_NAME", "kartify_db"),
            )
            self.cursor = self.con.cursor(dictionary=True)
        except Exception as e:
            print("Error while connecting to database:", e)

    def _get_cursor(self):
        try:
            self.con.ping(reconnect=True, attempts=3, delay=1)
        except Exception:
            self._connect()
        self.cursor = self.con.cursor(dictionary=True)
        return self.cursor

    # ---------------- Auth ----------------

    def register(self, username, email, password):
        try:
            cur = self._get_cursor()
            hashed = generate_password_hash(password)
            cur.execute(
                "INSERT INTO user (username, email, password) VALUES (%s, %s, %s)",
                (username, email, hashed),
            )
            self.con.commit()
            return 1
        except mysql.connector.IntegrityError:
            return -1  # email already exists
        except Exception as e:
            print("Register error:", e)
            return -1

    def login(self, email, password):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT * FROM user WHERE email = %s", (email,))
            row = cur.fetchone()
            if row and check_password_hash(row["password"], password):
                return row
            return None
        except Exception as e:
            print("Login error:", e)
            return None

    def view_profile(self, email):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT username, email, created_at FROM user WHERE email = %s", (email,))
            return cur.fetchone()
        except Exception as e:
            print("Profile error:", e)
            return None

    def update_password(self, email, old_password, new_password):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT password FROM user WHERE email = %s", (email,))
            row = cur.fetchone()
            if not row or not check_password_hash(row["password"], old_password):
                return -1
            cur.execute(
                "UPDATE user SET password = %s WHERE email = %s",
                (generate_password_hash(new_password), email),
            )
            self.con.commit()
            return 1
        except Exception as e:
            print("Update password error:", e)
            return -1

    def delete_account(self, email, password):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT password FROM user WHERE email = %s", (email,))
            row = cur.fetchone()
            if not row or not check_password_hash(row["password"], password):
                return -1
            cur.execute("DELETE FROM user WHERE email = %s", (email,))  # cascades
            self.con.commit()
            return 1
        except Exception as e:
            print("Delete error:", e)
            return -1

    # ---------------- Products ----------------

    def list_products(self, department=None):
        try:
            cur = self._get_cursor()
            if department:
                cur.execute(
                    "SELECT * FROM products WHERE department = %s ORDER BY category, name",
                    (department,),
                )
            else:
                cur.execute("SELECT * FROM products ORDER BY category, name")
            return cur.fetchall()
        except Exception as e:
            print("List products error:", e)
            return []

    def search_products(self, keyword, department=None):
        try:
            cur = self._get_cursor()
            term = f"%{keyword}%"
            if department:
                cur.execute(
                    "SELECT * FROM products WHERE (name LIKE %s OR category LIKE %s) AND department = %s",
                    (term, term, department),
                )
            else:
                cur.execute(
                    "SELECT * FROM products WHERE name LIKE %s OR category LIKE %s",
                    (term, term),
                )
            return cur.fetchall()
        except Exception as e:
            print("Search error:", e)
            return []

    def get_product(self, name):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT * FROM products WHERE name = %s", (name,))
            return cur.fetchone()
        except Exception as e:
            print("Get product error:", e)
            return None

    # ---------------- Cart ----------------

    def add_to_cart(self, email, product, price, quantity=1):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT cart_id, quantity FROM cart WHERE email = %s AND product = %s",
                (email, product),
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    "UPDATE cart SET quantity = quantity + %s WHERE cart_id = %s",
                    (quantity, existing["cart_id"]),
                )
            else:
                cur.execute(
                    "INSERT INTO cart (email, product, price, quantity) VALUES (%s, %s, %s, %s)",
                    (email, product, price, quantity),
                )
            self.con.commit()
            return 1
        except Exception as e:
            print("Add to cart error:", e)
            return -1

    def view_cart(self, email):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT * FROM cart WHERE email = %s ORDER BY added_date", (email,))
            return cur.fetchall()
        except Exception as e:
            print("View cart error:", e)
            return []

    def update_cart_quantity(self, email, cart_id, quantity):
        try:
            cur = self._get_cursor()
            if quantity <= 0:
                cur.execute("DELETE FROM cart WHERE cart_id = %s AND email = %s", (cart_id, email))
            else:
                cur.execute(
                    "UPDATE cart SET quantity = %s WHERE cart_id = %s AND email = %s",
                    (quantity, cart_id, email),
                )
            self.con.commit()
            return 1
        except Exception as e:
            print("Update cart error:", e)
            return -1

    def remove_from_cart(self, email, cart_id):
        try:
            cur = self._get_cursor()
            cur.execute("DELETE FROM cart WHERE cart_id = %s AND email = %s", (cart_id, email))
            self.con.commit()
            return 1
        except Exception as e:
            print("Remove from cart error:", e)
            return -1

    def clear_cart(self, email):
        try:
            cur = self._get_cursor()
            cur.execute("DELETE FROM cart WHERE email = %s", (email,))
            self.con.commit()
            return 1
        except Exception as e:
            print("Clear cart error:", e)
            return -1

    # ---------------- Orders ----------------

    def checkout(self, email):
        """Turn everything in the cart into orders, then empty the cart."""
        try:
            cart_items = self.view_cart(email)
            if not cart_items:
                return -1
            cur = self._get_cursor()
            for item in cart_items:
                cur.execute(
                    "INSERT INTO orders (email, product, quantity, price, status) "
                    "VALUES (%s, %s, %s, %s, 'Placed')",
                    (email, item["product"], item["quantity"], item["price"]),
                )
            self.con.commit()
            self.clear_cart(email)
            return 1
        except Exception as e:
            print("Checkout error:", e)
            return -1

    def add_order(self, email, product, price=0, quantity=1):
        try:
            cur = self._get_cursor()
            cur.execute(
                "INSERT INTO orders (email, product, quantity, price, status) "
                "VALUES (%s, %s, %s, %s, 'Placed')",
                (email, product, quantity, price),
            )
            self.con.commit()
            return 1
        except Exception as e:
            print("Order error:", e)
            return -1

    def _sync_order_status(self, order):
        """Demo simulation: auto-advance Placed -> Shipped -> Delivered with time.
        Swap this for a real courier webhook in production."""
        if order["status"] not in ("Placed", "Shipped"):
            return order
        elapsed = datetime.now() - order["order_date"]
        try:
            cur = self._get_cursor()
            if order["status"] == "Placed" and elapsed >= SHIP_AFTER:
                cur.execute(
                    "UPDATE orders SET status='Shipped', shipped_date=%s WHERE order_id=%s",
                    (datetime.now(), order["order_id"]),
                )
                self.con.commit()
                order["status"] = "Shipped"
                order["shipped_date"] = datetime.now()
            if order["status"] == "Shipped" and elapsed >= DELIVER_AFTER:
                cur.execute(
                    "UPDATE orders SET status='Delivered', delivered_date=%s WHERE order_id=%s",
                    (datetime.now(), order["order_id"]),
                )
                self.con.commit()
                order["status"] = "Delivered"
                order["delivered_date"] = datetime.now()
        except Exception as e:
            print("Status sync error:", e)
        return order

    def view_orders(self, email):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT * FROM orders WHERE email = %s ORDER BY order_date DESC", (email,)
            )
            orders = cur.fetchall()
            return [self._sync_order_status(o) for o in orders]
        except Exception as e:
            print("View orders error:", e)
            return []

    def cancel_order(self, email, order_id):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT status FROM orders WHERE order_id = %s AND email = %s",
                (order_id, email),
            )
            row = cur.fetchone()
            if not row or row["status"] in ("Cancelled", "Delivered"):
                return -1
            cur.execute(
                "UPDATE orders SET status = 'Cancelled' WHERE order_id = %s", (order_id,)
            )
            self.con.commit()
            return 1
        except Exception as e:
            print("Cancel error:", e)
            return -1

    def cancel_order_by_product(self, email, product):
        try:
            cur = self._get_cursor()
            cur.execute(
                "UPDATE orders SET status = 'Cancelled' WHERE email = %s AND product = %s "
                "AND status NOT IN ('Cancelled', 'Delivered')",
                (email, product),
            )
            self.con.commit()
            return cur.rowcount
        except Exception as e:
            print("Cancel by product error:", e)
            return -1

    def request_replacement(self, email, product):
        try:
            cur = self._get_cursor()
            cur.execute(
                "UPDATE orders SET status = 'Replacement Requested' WHERE email = %s "
                "AND product = %s AND status != 'Cancelled'",
                (email, product),
            )
            self.con.commit()
            return cur.rowcount
        except Exception as e:
            print("Replacement error:", e)
            return -1

    def get_order_history_products(self, email):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT DISTINCT product FROM orders WHERE email = %s", (email,))
            return [row["product"] for row in cur.fetchall()]
        except Exception as e:
            print("Order history error:", e)
            return []

    # ---------------- Reviews ----------------

    def add_review(self, email, product, rating, comment):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT review_id FROM reviews WHERE email = %s AND product = %s",
                (email, product),
            )
            if cur.fetchone():
                return -2  # already reviewed
            cur.execute(
                "INSERT INTO reviews (email, product, rating, comment) VALUES (%s, %s, %s, %s)",
                (email, product, rating, comment),
            )
            self.con.commit()
            return 1
        except Exception as e:
            print("Review error:", e)
            return -1

    def view_reviews(self, product):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT * FROM reviews WHERE product = %s ORDER BY review_date DESC", (product,)
            )
            return cur.fetchall()
        except Exception as e:
            print("View reviews error:", e)
            return []

    def average_rating(self, product):
        try:
            cur = self._get_cursor()
            cur.execute("SELECT AVG(rating) AS avg_rating FROM reviews WHERE product = %s", (product,))
            row = cur.fetchone()
            return round(row["avg_rating"], 1) if row and row["avg_rating"] else 0
        except Exception as e:
            print("Average rating error:", e)
            return 0

    # ---------------- Complaints ----------------

    def save_complaint(self, email, complaint, ai_response):
        try:
            cur = self._get_cursor()
            cur.execute(
                "INSERT INTO complaints (email, complaint, ai_response) VALUES (%s, %s, %s)",
                (email, complaint, ai_response),
            )
            self.con.commit()
            return 1
        except Exception as e:
            print("Save complaint error:", e)
            return -1

    def view_complaints(self, email):
        try:
            cur = self._get_cursor()
            cur.execute(
                "SELECT * FROM complaints WHERE email = %s ORDER BY complaint_date DESC", (email,)
            )
            return cur.fetchall()
        except Exception as e:
            print("View complaints error:", e)
            return []