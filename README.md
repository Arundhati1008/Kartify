# Kartify

A small e-commerce demo app: browse products, cart + checkout, order tracking,
reviews, and an AI shopping assistant / support agent (Google Gemini).

Originally a console (`input()`-based) Python script. Rebuilt here as a Flask
web app with a real front end.

## What changed from the original version

- **Real web UI** — Flask routes + Jinja templates instead of console `input()` loops.
- **Security fixes** — passwords are hashed (`werkzeug.security`), and the
  Gemini API key + DB password now live in a `.env` file instead of hardcoded
  in source. **The key found in the original files has likely already been
  seen by others — revoke/regenerate it in Google AI Studio before using this
  project.**
- **Shopping cart** — add multiple items, adjust quantity, then check out all
  at once (the original could only place one order at a time).
- **Order tracking timeline** — each order shows a Placed → Shipped →
  Delivered progress bar. For demo purposes this advances automatically based
  on elapsed time (1 min to "ship", 3 min to "deliver") so you can see the
  whole flow without needing a real warehouse/courier integration. Swap
  `SHIP_AFTER` / `DELIVER_AFTER` in `dbhelper.py` for a real status update
  hook in production.

## Setup

1. **Install dependencies**
   ```
   pip install -r requirements.txt
   ```

2. **Set up MySQL**
   ```
   mysql -u root -p < schema.sql
   ```
   This creates the `kartify_db` database, all tables, and a few sample products.

3. **Configure secrets**
   ```
   cp .env.example .env
   ```
   Then edit `.env` and fill in your MySQL password and a Gemini API key
   (get one free at https://aistudio.google.com/apikey). Generate a random
   `FLASK_SECRET_KEY` too — e.g. `python3 -c "import secrets; print(secrets.token_hex(32))"`.

4. **Run it**
   ```
   python3 app.py
   ```
   Open http://127.0.0.1:5000 in your browser.

## Project structure

```
app.py            Flask routes (the "controller")
dbhelper.py        All database access
ai_helper.py        Gemini calls (recommendations, smart assistant, support replies)
schema.sql          Database schema + sample data
templates/          HTML pages
static/css/         Styling
```

## Ideas for further extension (good for a resume bullet)

- Admin dashboard to manage products/stock and manually update order status
- Wishlist
- Email notifications on order/complaint updates
- Product images uploaded by users instead of stock photo URLs
- Pagination on the product catalog
- Deploy to Render/Railway (Flask) — note you'll need a managed MySQL instance
  (e.g. PlanetScale, Railway MySQL, or Aiven) since most free hosts don't
  bundle one
