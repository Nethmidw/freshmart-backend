import sqlite3

# This is the filename of your database.
# SQLite stores everything in ONE file — no server needed.
DB_FILE = "freshmart.db"


def get_connection():
    """Open a connection to the database and return it."""
    conn = sqlite3.connect(DB_FILE)
    # This makes rows behave like dictionaries (row["name"] instead of row[0])
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist yet.
    Run this once when the app starts."""
    conn = get_connection()
    cursor = conn.cursor()

    # ── USERS TABLE ──────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT    NOT NULL,
            email    TEXT    NOT NULL UNIQUE,
            password TEXT    NOT NULL,
            is_admin INTEGER DEFAULT 0
        )
    """)

    # ── CATEGORIES TABLE ─────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            key   TEXT NOT NULL UNIQUE,
            label TEXT NOT NULL,
            emoji TEXT NOT NULL
        )
    """)

    # ── PRODUCTS TABLE ───────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT    NOT NULL,
            cat      TEXT    NOT NULL,
            price    INTEGER NOT NULL,
            emoji    TEXT    NOT NULL,
            desc     TEXT
        )
    """)

    # ── ORDERS TABLE ─────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            order_ref  TEXT NOT NULL,
            user_id    INTEGER,
            name       TEXT NOT NULL,
            phone      TEXT,
            address    TEXT NOT NULL,
            city       TEXT,
            postal     TEXT,
            subtotal   INTEGER NOT NULL,
            delivery   INTEGER NOT NULL DEFAULT 150,
            total      INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # ── ORDER ITEMS TABLE ────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id   INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            name       TEXT NOT NULL,
            price      INTEGER NOT NULL,
            quantity   INTEGER NOT NULL
        )
    """)

    # ── SEED DEFAULT DATA ────────────────────────────────────
    existing = cursor.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if existing == 0:
        categories = [
            ("vegetables", "Vegetables", "🥦"),
            ("fruits",     "Fruits",     "🍎"),
            ("cakes",      "Cakes",      "🎂"),
            ("biscuits",   "Biscuits",   "🍪"),
            ("dairy",      "Dairy",      "🥛"),
        ]
        cursor.executemany(
            "INSERT INTO categories (key, label, emoji) VALUES (?, ?, ?)",
            categories
        )

    existing = cursor.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if existing == 0:
        products = [
            ("Broccoli",      "vegetables", 180,  "🥦", "Fresh organic broccoli"),
            ("Carrots",       "vegetables", 120,  "🥕", "Farm-fresh carrots, 500g"),
            ("Tomatoes",      "vegetables", 150,  "🍅", "Ripe red tomatoes, 500g"),
            ("Spinach",       "vegetables", 90,   "🌿", "Tender baby spinach"),
            ("Bell Pepper",   "vegetables", 200,  "🫑", "Mixed colour peppers"),
            ("Onions",        "vegetables", 80,   "🧅", "Red onions, 1kg bag"),
            ("Apple",         "fruits",     320,  "🍎", "Fuji apples, 4 pack"),
            ("Banana",        "fruits",     140,  "🍌", "Ripe bananas, bunch"),
            ("Mango",         "fruits",     280,  "🥭", "Sweet Alphonso mangoes"),
            ("Watermelon",    "fruits",     450,  "🍉", "Whole watermelon, ~3kg"),
            ("Grapes",        "fruits",     390,  "🍇", "Seedless green grapes"),
            ("Pineapple",     "fruits",     260,  "🍍", "Sweet golden pineapple"),
            ("Chocolate Cake","cakes",      1800, "🎂", "Rich dark chocolate, 500g"),
            ("Vanilla Sponge","cakes",      1500, "🍰", "Light fluffy vanilla sponge"),
            ("Red Velvet",    "cakes",      2200, "🧁", "Classic red velvet slice"),
            ("Butter Biscuits","biscuits",  350,  "🍪", "Crispy butter cookies, 200g"),
            ("Digestives",    "biscuits",   290,  "🫓", "Whole wheat digestives"),
            ("Cream Crackers","biscuits",   220,  "🥮", "Light cream crackers"),
            ("Milk",          "dairy",      180,  "🥛", "Full cream milk, 1L"),
            ("Yoghurt",       "dairy",      250,  "🫙", "Greek yoghurt, 400g"),
            ("Cheese",        "dairy",      680,  "🧀", "Cheddar block, 200g"),
        ]
        cursor.executemany(
            "INSERT INTO products (name, cat, price, emoji, desc) VALUES (?,?,?,?,?)",
            products
        )

    existing = cursor.execute(
        "SELECT COUNT(*) FROM users WHERE email = ?", ("admin@freshmart.lk",)
    ).fetchone()[0]
    if existing == 0:
        cursor.execute(
            "INSERT INTO users (name, email, password, is_admin) VALUES (?, ?, ?, ?)",
            ("Admin", "admin@freshmart.lk", "admin123", 1)
        )

    conn.commit()
    conn.close()
    print("✅ Database ready.")
