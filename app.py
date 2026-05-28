from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from database import get_connection, init_db
import random
import string

# Create the Flask application
app = Flask(__name__, static_folder="static")
# Allow the HTML file to talk to this server (CORS = Cross-Origin Resource Sharing)
CORS(app)


# ── SERVE THE HTML FILE ─────────────────────────────────────
# When someone visits http://localhost:5000 they get freshmart.html
@app.route("/")
def index():
    return send_from_directory("static", "freshmart.html")


# ── HELPER: turn a database row into a plain dict ────────────
def row_to_dict(row):
    return dict(row) if row else None


# ════════════════════════════════════════════════════════════
#   PRODUCTS
# ════════════════════════════════════════════════════════════

@app.route("/api/products", methods=["GET"])
def get_products():
    """Return all products. Optional ?cat=vegetables to filter."""
    category = request.args.get("cat")  # e.g. /api/products?cat=fruits
    conn = get_connection()
    if category and category != "all":
        rows = conn.execute(
            "SELECT * FROM products WHERE cat = ?", (category,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


@app.route("/api/products", methods=["POST"])
def add_product():
    """Admin: add a new product. Send JSON body with name, cat, price, emoji, desc."""
    data = request.get_json()
    if not data.get("name") or not data.get("price"):
        return jsonify({"error": "name and price are required"}), 400
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, cat, price, emoji, desc) VALUES (?,?,?,?,?)",
        (data["name"], data.get("cat", "vegetables"),
         int(data["price"]), data.get("emoji", "📦"), data.get("desc", ""))
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id, "message": "Product added"}), 201


@app.route("/api/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    """Admin: edit an existing product."""
    data = request.get_json()
    conn = get_connection()
    conn.execute(
        "UPDATE products SET name=?, cat=?, price=?, emoji=?, desc=? WHERE id=?",
        (data["name"], data["cat"], int(data["price"]),
         data["emoji"], data["desc"], product_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Product updated"})


@app.route("/api/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    """Admin: remove a product."""
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Product deleted"})


# ════════════════════════════════════════════════════════════
#   CATEGORIES
# ════════════════════════════════════════════════════════════

@app.route("/api/categories", methods=["GET"])
def get_categories():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM categories").fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


# ════════════════════════════════════════════════════════════
#   AUTH (login / register)
# ════════════════════════════════════════════════════════════

@app.route("/api/login", methods=["POST"])
def login():
    """Check email + password and return user info if correct."""
    data = request.get_json()
    email = data.get("email", "").strip()
    password = data.get("password", "")
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE email = ? AND password = ?", (email, password)
    ).fetchone()
    conn.close()
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401
    u = row_to_dict(user)
    del u["password"]   # Never send the password back to the browser!
    return jsonify(u)


@app.route("/api/register", methods=["POST"])
def register():
    """Create a new user account."""
    data = request.get_json()
    name = (data.get("first", "") + " " + data.get("last", "")).strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")
    if not name or not email or not password:
        return jsonify({"error": "All fields required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, password)
        )
        conn.commit()
    except Exception:
        conn.close()
        return jsonify({"error": "Email already registered"}), 409
    conn.close()
    return jsonify({"name": name, "email": email, "is_admin": 0}), 201


# ════════════════════════════════════════════════════════════
#   ORDERS
# ════════════════════════════════════════════════════════════

@app.route("/api/orders", methods=["POST"])
def place_order():
    """Save a completed order to the database."""
    data = request.get_json()

    # Generate a unique order reference like FM-84921
    order_ref = "FM-" + "".join(random.choices(string.digits, k=5))

    subtotal = data.get("subtotal", 0)
    delivery = 150
    total = subtotal + delivery

    conn = get_connection()
    cursor = conn.cursor()

    # Save the order header
    cursor.execute("""
        INSERT INTO orders (order_ref, user_id, name, phone, address, city, postal,
                            subtotal, delivery, total)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (order_ref, data.get("user_id"), data["name"],
          data.get("phone"), data["address"],
          data.get("city"), data.get("postal"),
          subtotal, delivery, total))
    order_id = cursor.lastrowid

    # Save each item in the order
    for item in data.get("items", []):
        cursor.execute("""
            INSERT INTO order_items (order_id, product_id, name, price, quantity)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, item["id"], item["name"], item["price"], item["quantity"]))

    conn.commit()
    conn.close()
    return jsonify({"order_ref": order_ref, "total": total}), 201


@app.route("/api/orders", methods=["GET"])
def list_orders():
    """Admin: view all orders."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


# ════════════════════════════════════════════════════════════
#   START THE SERVER
# ════════════════════════════════════════════════════════════

if __name__ == "__main__":
    init_db()   # Create tables and seed data on first run
    app.run(debug=True, port=5000)
    # Visit: http://localhost:5000
