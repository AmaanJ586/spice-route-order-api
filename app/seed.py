import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "spice_route.db")


def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS orders")
    cur.execute("DROP TABLE IF EXISTS reservations")
    cur.execute("DROP TABLE IF EXISTS menu_items")
    cur.execute("DROP TABLE IF EXISTS users")

    cur.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price_usd REAL NOT NULL,
            available INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_code TEXT NOT NULL,
            guest_label TEXT NOT NULL,
            created_by TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            FOREIGN KEY (item_id) REFERENCES menu_items (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_code TEXT NOT NULL,
            guest_label TEXT NOT NULL,
            party_size INTEGER NOT NULL,
            slot_time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'confirmed'
        )
        """
    )

    sample_users = [
        ("staff1", "spice123", "staff"),
        ("guest_a", "guest123", "guest"),
        ("guest_b", "guest123", "guest"),
    ]
    cur.executemany(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        sample_users,
    )

    sample_menu = [
        ("Cardamom Chai", "Beverages", 3.50, 1),
        ("Mango Lassi", "Beverages", 4.50, 1),
        ("Samosa Chaat", "Starters", 7.00, 1),
        ("Chargrilled Paneer Tikka", "Starters", 11.50, 1),
        ("Slow-Simmered Butter Chicken", "Mains", 16.00, 1),
        ("Cumin Jeera Rice", "Sides", 4.00, 1),
        ("Garlic Naan", "Sides", 3.25, 1),
        ("Pistachio Kulfi", "Desserts", 6.00, 1),
    ]
    cur.executemany(
        "INSERT INTO menu_items (name, category, price_usd, available) VALUES (?, ?, ?, ?)",
        sample_menu,
    )

    sample_orders = [
        ("T-01", "Sample Guest A", "guest_a", 5, 1, "open"),
        ("T-01", "Sample Guest A", "guest_a", 7, 2, "open"),
        ("T-02", "Sample Guest B", "guest_b", 4, 1, "preparing"),
        ("T-03", "Sample Guest C", "guest_b", 3, 1, "served"),
    ]
    cur.executemany(
        "INSERT INTO orders (table_code, guest_label, created_by, item_id, quantity, status) VALUES (?, ?, ?, ?, ?, ?)",
        sample_orders,
    )

    sample_reservations = [
        ("T-01", "Sample Guest A", 2, "2026-12-20T19:00:00", "confirmed"),
        ("T-04", "Sample Guest D", 4, "2026-12-20T20:00:00", "confirmed"),
        ("T-05", "Sample Guest E", 3, "2026-12-20T20:30:00", "confirmed"),
    ]
    cur.executemany(
        "INSERT INTO reservations (table_code, guest_label, party_size, slot_time, status) VALUES (?, ?, ?, ?, ?)",
        sample_reservations,
    )

    conn.commit()
    conn.close()
    print(f"Seeded sample database at {DB_PATH}")


if __name__ == "__main__":
    seed()
