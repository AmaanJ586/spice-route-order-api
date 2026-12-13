import os
import sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "spice_route.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "spice-route-order-api"}), 200


@app.route("/menu", methods=["GET"])
def list_menu():
    conn = get_db()
    rows = conn.execute("SELECT * FROM menu_items ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200


@app.route("/orders", methods=["GET", "POST"])
def orders_collection():
    conn = get_db()
    if request.method == "GET":
        rows = conn.execute(
            """
            SELECT orders.*, menu_items.name AS item_name, menu_items.price_usd
            FROM orders
            JOIN menu_items ON orders.item_id = menu_items.id
            ORDER BY orders.id ASC
            """
        ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows]), 200

    data = request.get_json(silent=True) or {}
    table_code = data.get("table_code", "T-01")
    guest_label = data.get("guest_label", "Sample Walk-In")
    item_id = data.get("item_id")
    quantity = data.get("quantity", 1)

    if not item_id:
        conn.close()
        return jsonify({"error": "item_id is required"}), 400

    cur = conn.execute(
        "INSERT INTO orders (table_code, guest_label, item_id, quantity, status) VALUES (?, ?, ?, ?, 'open')",
        (table_code, guest_label, item_id, quantity),
    )
    conn.commit()
    order_id = cur.lastrowid
    created = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()
    return jsonify(dict(created)), 201


@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "order not found"}), 404
    return jsonify(dict(row)), 200


@app.route("/reservations", methods=["GET", "POST"])
def reservations_collection():
    conn = get_db()
    if request.method == "GET":
        rows = conn.execute("SELECT * FROM reservations ORDER BY id ASC").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows]), 200

    data = request.get_json(silent=True) or {}
    table_code = data.get("table_code", "T-02")
    guest_label = data.get("guest_label", "Sample Guest")
    party_size = data.get("party_size", 2)
    slot_time = data.get("slot_time", "2026-12-21T19:00:00")

    cur = conn.execute(
        "INSERT INTO reservations (table_code, guest_label, party_size, slot_time, status) VALUES (?, ?, ?, ?, 'confirmed')",
        (table_code, guest_label, party_size, slot_time),
    )
    conn.commit()
    res_id = cur.lastrowid
    created = conn.execute("SELECT * FROM reservations WHERE id = ?", (res_id,)).fetchone()
    conn.close()
    return jsonify(dict(created)), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
