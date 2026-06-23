import os
import psycopg2  # type: ignore
from dotenv import load_dotenv
load_dotenv()  # must run before importing ai_helper

from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

from dbhelper import DBHelper
from ai_helper import get_recommendations, smart_order_suggestion, handle_complaint

load_dotenv()

def get_db_connection():
    conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
    return conn
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")

db = DBHelper()





def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "email" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_cart_count():
    if "email" in session:
        count = sum(item["quantity"] for item in db.view_cart(session["email"]))
        return {"cart_count": count}
    return {"cart_count": 0}


# ---------------- Auth ----------------

@app.route("/")
def home():
    return redirect(url_for("products"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        result = db.register(username, email, password)
        if result == 1:
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        flash("Registration failed. That email may already be in use.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = db.login(email, password)
        if user:
            session["email"] = user["email"]
            session["username"] = user["username"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("products"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("login"))


# ---------------- Products / Catalog ----------------

@app.route("/products")
@login_required
def products():
    keyword = request.args.get("q", "").strip()
    dept = request.args.get("dept", "Fashion").strip()
    department_filter = None if dept.lower() == "all" else dept
    if keyword:
        items = db.search_products(keyword, department=department_filter)
    else:
        items = db.list_products(department=department_filter)
    return render_template("products.html", products=items, keyword=keyword, dept=dept)


# ---------------- Cart ----------------

@app.route("/cart")
@login_required
def cart():
    items = db.view_cart(session["email"])
    total = sum(float(i["price"]) * i["quantity"] for i in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add", methods=["POST"])
@login_required
def cart_add():
    product_name = request.form["product"]
    product = db.get_product(product_name)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("products"))
    db.add_to_cart(session["email"], product["name"], product["price"], quantity=1)
    flash(f"Added '{product['name']}' to your cart.", "success")
    return redirect(request.referrer or url_for("products"))


@app.route("/cart/update", methods=["POST"])
@login_required
def cart_update():
    cart_id = int(request.form["cart_id"])
    quantity = int(request.form["quantity"])
    db.update_cart_quantity(session["email"], cart_id, quantity)
    return redirect(url_for("cart"))


@app.route("/cart/remove", methods=["POST"])
@login_required
def cart_remove():
    cart_id = int(request.form["cart_id"])
    db.remove_from_cart(session["email"], cart_id)
    flash("Item removed from cart.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/checkout", methods=["POST"])
@login_required
def checkout():
    result = db.checkout(session["email"])
    if result == 1:
        flash("Order placed! Track its progress on the Orders page.", "success")
        return redirect(url_for("orders"))
    flash("Your cart is empty.", "error")
    return redirect(url_for("cart"))













@app.route("/initdb")
def init_db():
    cur = db._get_cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(100) NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        password VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS products (
        id SERIAL PRIMARY KEY,
        name VARCHAR(200) UNIQUE NOT NULL,
        category VARCHAR(100),
        department VARCHAR(100),
        price NUMERIC(10,2),
        description TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS cart (
        cart_id SERIAL PRIMARY KEY,
        email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
        product VARCHAR(200),
        price NUMERIC(10,2),
        quantity INT DEFAULT 1,
        added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS orders (
        order_id SERIAL PRIMARY KEY,
        email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
        product VARCHAR(200),
        quantity INT DEFAULT 1,
        price NUMERIC(10,2),
        status VARCHAR(50) DEFAULT 'Placed',
        order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        shipped_date TIMESTAMP,
        delivered_date TIMESTAMP
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS reviews (
        review_id SERIAL PRIMARY KEY,
        email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
        product VARCHAR(200),
        rating INT CHECK (rating BETWEEN 1 AND 5),
        comment TEXT,
        review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS complaints (
        complaint_id SERIAL PRIMARY KEY,
        email VARCHAR(100) REFERENCES users(email) ON DELETE CASCADE,
        complaint TEXT,
        ai_response TEXT,
        complaint_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    db.con.commit()
    return "Tables created!"


# ---------------- Orders ----------------

ORDER_STAGES = ["Placed", "Shipped", "Delivered"]


@app.route("/orders")
@login_required
def orders():
    items = db.view_orders(session["email"])
    return render_template("orders.html", orders=items, stages=ORDER_STAGES)


@app.route("/orders/cancel", methods=["POST"])
@login_required
def cancel_order():
    order_id = int(request.form["order_id"])
    result = db.cancel_order(session["email"], order_id)
    if result == 1:
        flash("Order cancelled.", "success")
    else:
        flash("That order can no longer be cancelled.", "error")
    return redirect(url_for("orders"))


# ---------------- Reviews ----------------

@app.route("/reviews/<product>", methods=["GET", "POST"])
@login_required
def reviews(product):
    if request.method == "POST":
        rating = int(request.form["rating"])
        comment = request.form["comment"].strip()
        result = db.add_review(session["email"], product, rating, comment)
        if result == 1:
            flash("Review added. Thanks for the feedback!", "success")
        elif result == -2:
            flash("You've already reviewed this product.", "error")
        else:
            flash("Could not add review.", "error")
        return redirect(url_for("reviews", product=product))

    items = db.view_reviews(product)
    avg = db.average_rating(product)
    return render_template("reviews.html", product=product, reviews=items, avg=avg)


# ---------------- Profile ----------------

@app.route("/profile")
@login_required
def profile():
    data = db.view_profile(session["email"])
    return render_template("profile.html", profile=data)


@app.route("/profile/password", methods=["POST"])
@login_required
def update_password():
    old_pass = request.form["old_password"]
    new_pass = request.form["new_password"]
    confirm = request.form["confirm_password"]

    if new_pass != confirm:
        flash("New passwords do not match.", "error")
        return redirect(url_for("profile"))

    result = db.update_password(session["email"], old_pass, new_pass)
    if result == 1:
        flash("Password updated successfully!", "success")
    else:
        flash("Current password is incorrect.", "error")
    return redirect(url_for("profile"))


@app.route("/profile/delete", methods=["POST"])
@login_required
def delete_account():
    password = request.form["password"]
    result = db.delete_account(session["email"], password)
    if result == 1:
        session.clear()
        flash("Account deleted. We're sorry to see you go.", "success")
        return redirect(url_for("login"))
    flash("Incorrect password. Account not deleted.", "error")
    return redirect(url_for("profile"))


# ---------------- AI Features ----------------

@app.route("/ai/recommendations")
@login_required
def ai_recommendations():
    history = db.get_order_history_products(session["email"])
    result = get_recommendations(history)
    return render_template("ai_recommendations.html", result=result, history=history)


@app.route("/ai/assistant", methods=["GET", "POST"])
@login_required
def ai_assistant():
    suggestion = None
    if request.method == "POST":
        budget = request.form["budget"]
        category = request.form["category"]
        brand = request.form.get("brand", "")
        catalog = db.list_products()
        suggestion = smart_order_suggestion(budget, category, brand, catalog)
    return render_template("ai_assistant.html", suggestion=suggestion)


@app.route("/ai/support", methods=["GET", "POST"])
@login_required
def ai_support():
    ai_response = None
    if request.method == "POST":
        complaint = request.form["complaint"].strip()
        ai_response = handle_complaint(session["email"], complaint)
        db.save_complaint(session["email"], complaint, ai_response)
        session["last_complaint_product_choices"] = db.get_order_history_products(session["email"])
    my_orders = db.get_order_history_products(session["email"])
    return render_template("ai_support.html", ai_response=ai_response, my_orders=my_orders)


@app.route("/ai/support/action", methods=["POST"])
@login_required
def ai_support_action():
    action = request.form["action"]
    product = request.form.get("product")

    if action == "cancel" and product:
        result = db.cancel_order_by_product(session["email"], product)
        if result and result > 0:
            flash(f"Order for '{product}' cancelled. Refund in 5-7 business days.", "success")
        else:
            flash("No active order found for that product.", "error")
    elif action == "replace" and product:
        result = db.request_replacement(session["email"], product)
        if result and result > 0:
            flash(f"Replacement requested for '{product}'. We'll be in touch within 24 hours.", "success")
        else:
            flash("No active order found for that product.", "error")
    else:
        flash("No action taken.", "success")

    return redirect(url_for("ai_support"))


@app.route("/complaints")
@login_required
def complaints():
    items = db.view_complaints(session["email"])
    return render_template("complaints.html", complaints=items)


if __name__ == "__main__":
    app.run(debug=True)