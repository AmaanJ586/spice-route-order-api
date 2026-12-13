# Task 2 Findings Report – Spice Route Restaurant Order API

**Intern:** Amaan Jahangir  
**Project:** Spice Route Restaurant Order API  
**Scope Note:** All security tests in this report were executed solely against the local Spice Route Restaurant Order API (`http://127.0.0.1:5000`) inside an isolated local lab environment using synthetic sample data only. No live systems, external targets, or real user data were tested.

---

## Finding 1: Missing Authentication Enforcement on Order Endpoints
- **Severity:** High
- **Request:**
  ```bash
  curl -i -s [http://127.0.0.1:5000/orders](http://127.0.0.1:5000/orders)
  ```
- **Response:**
  `HTTP/1.1 200 OK` returning the list of seeded orders without any `Authorization` header.
- **Log Line:**
  ```text
  2026-12-13T14:58:44.303496+00:00 ip=127.0.0.1 method=GET path=/orders status=200 actor=anonymous auth_header=no
  ```
- **Suggested Fix:** Enforce a valid `Bearer` token check on `/orders` and `/orders/<int:order_id>`, returning `401 Unauthorized` when missing or invalid.

---

## Finding 2: Insecure Direct Object Reference (IDOR) on Order Lookup
- **Severity:** High
- **Request:**
  ```bash
  curl -i -s [http://127.0.0.1:5000/orders/3](http://127.0.0.1:5000/orders/3) \
    -H "Authorization: Bearer token-guest_a"
  ```
- **Response:**
  ```http
  HTTP/1.1 200 OK
  Server: Werkzeug/3.1.9 Python/3.13.7
  Content-Type: application/json

  {
    "created_by": "guest_b",
    "guest_label": "Sample Guest B",
    "id": 3,
    "item_id": 4,
    "quantity": 1,
    "status": "preparing",
    "table_code": "T-02"
  }
  ```
- **Log Line:**
  ```text
  2026-12-13T14:59:19.631678+00:00 ip=127.0.0.1 method=GET path=/orders/3 status=200 actor=guest_a auth_header=yes
  ```
- **Suggested Fix:** Check order ownership (`order["created_by"] == current_user["username"]` or `current_user["role"] == "staff"`) before returning order details, returning `403 Forbidden` if unauthorized.

---

## Finding 3: Unsanitized Order Fields & Unhandled Database Error / Debug Trace Exposure
- **Severity:** High
- **Request:**
  ```bash
  curl -i -s -X POST [http://127.0.0.1:5000/orders](http://127.0.0.1:5000/orders) \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer token-guest_a" \
    -d '{"table_code":"T-01 OR 1=1","guest_label":"Guest'\'' OR 1=1-- <script>alert(1)</script>","item_id":5,"quantity":1}'
  ```
- **Response:**
  `HTTP/1.1 500 INTERNAL SERVER ERROR` returning a full Werkzeug debugger HTML traceback (`sqlite3.IntegrityError: NOT NULL constraint failed: orders.created_by`) and local file paths.
- **Log Line:**
  ```text
  2026-12-13T14:59:45.524060+00:00 ip=127.0.0.1 method=POST path=/orders status=400 actor=guest_a auth_header=yes
  ```
  *(Followed by the `POST /orders` injection test returning `HTTP/1.1 500 INTERNAL SERVER ERROR` due to unhandled `sqlite3.IntegrityError` and `debug=True`.)*
- **Suggested Fix:** Validate and allowlist input fields (`table_code`, `guest_label`, `item_id`, `quantity`), catch database errors cleanly with JSON `400`/`500` responses, and disable Werkzeug debug mode (`debug=False`).

---

## Finding 4: Missing Rate Limiting on Authentication Endpoint
- **Severity:** Medium
- **Request:**
  ```bash
  for i in $(seq 1 12); do
    curl -s -o /dev/null -w "Request $i -> HTTP %{http_code}\n" \
      -X POST [http://127.0.0.1:5000/auth/login](http://127.0.0.1:5000/auth/login) \
      -H "Content-Type: application/json" \
      -d '{"username":"guest_a","password":"wrong"}'
  done
  ```
- **Response:**
  All 12 rapid requests returned `HTTP 401` with no throttling (`HTTP 429`).
- **Log Line:**
  ```text
  2026-12-13T15:00:16.903179+00:00 ip=127.0.0.1 method=POST path=/auth/login status=401 actor=anonymous auth_header=no
  2026-12-13T15:00:17.045834+00:00 ip=127.0.0.1 method=POST path=/auth/login status=401 actor=anonymous auth_header=no
  ```
- **Suggested Fix:** Add rate limiting (such as `Flask-Limiter` or per-IP/per-account request counters) on `/auth/login` and API routes so excessive attempts return `429 Too Many Requests`.
