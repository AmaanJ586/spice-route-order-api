from collections import defaultdict, deque
from datetime import datetime, timezone
import os
import sqlite3
import time
from flask import Flask, g, jsonify, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "spice_route.db")
LOG_PATH = os.path.join(BASE_DIR, "api_requests.log")

TOKENS = {
    "token-staff1": {"username": "staff1", "role": "staff"},
    "token-guest_a": {"username": "guest_a", "role": "guest"},
    "token-guest_b": {"username": "guest_b", "role": "guest"},
}

# Sliding-window rate limiters per IP (60-second window)
RATE_LIMIT_WINDOW_SECONDS = 60
MAX_LOGIN_ATTEMPTS = 5
MAX_ORDER_REQUESTS = 15

rate_buckets = defaultdict(deque)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def current_user():
    auth_header = request.headers.get("Authorization", "")
    parts = auth_header.split(" ", 1)
    if len(parts) == 2 and parts[0] == "Bearer":
        token = parts[1].strip()
        return TOKENS.get(token)
    return None


def require_auth():
    if not getattr(g, "user", None):
        return jsonify({"error": "authentication required"}), 401
    return None


def check_rate_limit(bucket_key, max_requests):
    now = time.monotonic()
    q = rate_buckets[bucket_key]
    while q and (now - q[0]) > RATE_LIMIT_WINDOW_SECONDS:
        q.popleft()
    if len(q) >= max_requests:
        return True
    q.append(now)
    return False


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
    client_ip = request.remote_addr or "unknown"
    if check_rate_limit(f"login:{client_ip}", MAX_LOGIN_ATTEMPTS):
        return jsonify({"error": "too many login attempts"}), 429

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid JSON payload"}), 400

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    try:
        conn = get_db()
        user = conn.execute(
            "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
            (username, password),
        ).fetchone()
        conn.close()
    except sqlite3.Error:
        return jsonify({"error": "service unavailable"}), 500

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
    try:
        conn = get_db()
        rows = conn.execute("SELECT * FROM menu_items ORDER BY id ASC").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows]), 200
    except sqlite3.Error:
        return jsonify({"error": "database error"}), 500


@app.route("/orders", methods=["GET", "POST"])
def orders_collection():
    client_ip = request.remote_addr or "unknown"
    if check_rate_limit(f"orders:{client_ip}", MAX_ORDER_REQUESTS):
        return jsonify({"error": "too many order requests"}), 429

    auth_err = require_auth()
    if auth_err:
        return auth_err

    try:
        conn = get_db()
        if request.method == "GET":
            if g.user["role"] == "staff":
                rows = conn.execute(
                    """
                    SELECT orders.*, menu_items.name AS item_name, menu_items.price_usd
                    FROM orders
                    JOIN menu_items ON orders.item_id = menu_items.id
                    ORDER BY orders.id ASC
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT orders.*, menu_items.name AS item_name, menu_items.price_usd
                    FROM orders
                    JOIN menu_items ON orders.item_id = menu_items.id
                    WHERE orders.created_by = ?
                    ORDER BY orders.id ASC
                    """,
                    (g.user["username"],),
                ).fetchall()
            conn.close()
            return jsonify([dict(r) for r in rows]), 200

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            conn.close()
            return jsonify({"error": "invalid JSON payload"}), 400

        table_code = str(data.get("table_code", "T-01")).strip()
        guest_label = str(data.get("guest_label", "Sample Walk-In")).strip()
        item_id = data.get("item_id")
        quantity = data.get("quantity", 1)

        if not isinstance(item_id, int) or isinstance(item_id, bool) or item_id <= 0:
            conn.close()
            return jsonify({"error": "item_id must be a positive integer"}), 400

        if not isinstance(quantity, int) or isinstance(quantity, bool) or not (1 <= quantity <= 50):
            conn.close()
            return jsonify({"error": "quantity must be an integer between 1 and 50"}), 400

        if not table_code or len(table_code) > 8 or not table_code.replace("-", "").isalnum():
            conn.close()
            return jsonify({"error": "invalid table_code format"}), 400

        if not (1 <= len(guest_label) <= 50) or any(ch in guest_label for ch in ["<", ">", ";", "--"]):
            conn.close()
            return jsonify({"error": "invalid characters or length in guest_label"}), 400

        menu_item = conn.execute(
            "SELECT id FROM menu_items WHERE id = ? AND available = 1",
            (item_id,),
        ).fetchone()
        if not menu_item:
            conn.close()
            return jsonify({"error": "menu item not found or unavailable"}), 400

        cur = conn.execute(
            """
            INSERT INTO orders (table_code, guest_label, created_by, item_id, quantity, status)
            VALUES (?, ?, ?, ?, ?, 'open')
            """,
            (table_code, guest_label, g.user["username"], item_id, quantity),
        )
        conn.commit()
        order_id = cur.lastrowid
        created = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        conn.close()
        return jsonify(dict(created)), 201
    except sqlite3.Error:
        return jsonify({"error": "database error"}), 500


@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    auth_err = require_auth()
    if auth_err:
        return auth_err

    try:
        conn = get_db()
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        conn.close()
    except sqlite3.Error:
        return jsonify({"error": "database error"}), 500

    if not row:
        return jsonify({"error": "order not found"}), 404

    if g.user["role"] != "staff" and row["created_by"] != g.user["username"]:
        return jsonify({"error": "forbidden"}), 403

    return jsonify(dict(row)), 200


@app.route("/reservations", methods=["GET", "POST"])
def reservations_collection():
    try:
        conn = get_db()
        if request.method == "GET":
            rows = conn.execute("SELECT * FROM reservations ORDER BY id ASC").fetchall()
            conn.close()
            return jsonify([dict(r) for r in rows]), 200

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            conn.close()
            return jsonify({"error": "invalid JSON payload"}), 400

        table_code = str(data.get("table_code", "T-02")).strip()
        guest_label = str(data.get("guest_label", "Sample Guest")).strip()
        party_size = data.get("party_size", 2)
        slot_time = str(data.get("slot_time", "2026-12-21T19:00:00")).strip()

        if not isinstance(party_size, int) or isinstance(party_size, bool) or not (1 <= party_size <= 20):
            conn.close()
            return jsonify({"error": "party_size must be between 1 and 20"}), 400

        cur = conn.execute(
            """
            INSERT INTO reservations (table_code, guest_label, party_size, slot_time, status)
            VALUES (?, ?, ?, ?, 'confirmed')
            """,
            (table_code, guest_label, party_size, slot_time),
        )
        conn.commit()
        res_id = cur.lastrowid
        created = conn.execute("SELECT * FROM reservations WHERE id = ?", (res_id,)).fetchone()
        conn.close()
        return jsonify(dict(created)), 201
    except sqlite3.Error:
        return jsonify({"error": "database error"}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)





















































































































































