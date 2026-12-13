from datetime import datetime, timezone
import os
import sqlite3
from flask import Flask,g, jsonify, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "spice_route.db")
LOG_PATH = os.path.join(BASE_DIR, "api_requests.log")

# Deliberately weak/predictable token map for Task 2 security testing
TOKENS = {
    "token-staff1": {"username": "staff1", "role": "staff"},
    "token-guest_a": {"username": "guest_a", "role": "guest"},
    "token-guest_b": {"username": "guest_b", "role": "guest"},
}

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def current_user():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        return TOKENS.get(token)
    return None


@app.before_request
def attach_user():
    g.user = current_user()


@app.after_request
def log_request(response):
    ts = datetime.now(timezone.utc).isoformat()
    actor = g.user["username"] if getattr(g, "user", None) else "anonymous"
    auth_present = "yes" if request.headers.get("Authorization") else "no"
    line = (
        f"{ts} ip={request.remote_addr} method={request.method} "
        f"path={request.full_path.rstrip('?')} status={response.status_code} "
        f"actor={actor} auth_header={auth_present}\n"
    )
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line)
    return response

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "spice-route-order-api"}), 200

@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    conn = get_db()
    user = conn.execute(
        "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
        (username, password),
    ).fetchone()
    conn.close()

    if not user:
        return jsonify({"error": "invalid credentials"}), 401

    token = f"token-{user['username']}"
    return jsonify(
        {
            "token": token,
            "token_type": "Bearer",
            "user": {"username": user["username"], "role": user["role"]},
        }
    ), 200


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
    created_by = g.user["username"] if g.user else "anonymous"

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
