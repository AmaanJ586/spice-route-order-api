# Task 3 Remediation & Before/After Verification Report – Spice Route Restaurant Order API

**Intern:** Amaan Jahangir  
**Project:** Spice Route Restaurant Order API  
**Scope Note:** All fixes and verification checks were executed solely against the local Spice Route Restaurant Order API (`http://127.0.0.1:5000`) inside an isolated local lab environment using synthetic sample data only.

---

## Finding 1: Missing Authentication Enforcement on Order Endpoints
- **Fix Applied:** Enforced `Bearer` token validation (`require_auth()`) on `/orders` and `/orders/<int:order_id>`, returning `401 Unauthorized` when missing or invalid.
- **Before vs. After:**

| Aspect | Before (Task 2) | After (Task 3) |
| :--- | :--- | :--- |
| **Request** | `GET /orders` (no `Authorization` header) | `GET /orders` (no `Authorization` header) |
| **Status & Response** | `HTTP/1.1 200 OK` returning seeded orders (`actor=anonymous`) | `HTTP/1.1 401` — `{"error":"authentication required"}` |

---

## Finding 2: Insecure Direct Object Reference (IDOR) on Order Lookup
- **Fix Applied:** Restricted `GET /orders/<int:order_id>` and `GET /orders` so non-staff users can only access orders where `created_by == g.user["username"]`, returning `403 Forbidden` otherwise.
- **Before vs. After:**

| Aspect | Before (Task 2) | After (Task 3) |
| :--- | :--- | :--- |
| **Request** | `GET /orders/3` with `Authorization: Bearer token-guest_a` | `GET /orders/3` with `Authorization: Bearer token-guest_a` |
| **Status & Response** | `HTTP/1.1 200 OK` exposing `guest_b`'s order (`id: 3`, `created_by: "guest_b"`) | `HTTP/1.1 403` — `{"error":"forbidden"}` |

---

## Finding 3: Unsanitized Order Fields & Unhandled Database Error / Debug Trace Exposure
- **Fix Applied:** Added parameterized SQL queries (`?`), strict validation on `table_code`, `guest_label`, `item_id`, and `quantity`, clean JSON error handling (`400`/`500`), and disabled Werkzeug debug mode (`debug=False`).
- **Before vs. After:**

| Aspect | Before (Task 2) | After (Task 3) |
| :--- | :--- | :--- |
| **Request** | `POST /orders` with `table_code="T-01 OR 1=1"` and `guest_label="Guest' OR 1=1-- <script>alert(1)</script>"` | Same `POST /orders` injection payload |
| **Status & Response** | `HTTP/1.1 500 INTERNAL SERVER ERROR` leaking Werkzeug debugger HTML & `sqlite3.IntegrityError` | `HTTP/1.1 400` — `{"error":"invalid table_code format"}` |

---

## Finding 4: Missing Rate Limiting on Authentication & Order Endpoints
- **Fix Applied:** Added a sliding-window per-IP rate limiter (`check_rate_limit()`) on `/auth/login` (5 attempts per 60s) and `/orders` (15 requests per 60s), returning `429 Too Many Requests` when exceeded.
- **Before vs. After:**

| Aspect | Before (Task 2) | After (Task 3) |
| :--- | :--- | :--- |
| **Request** | Rapid repeated `POST /auth/login` attempts with invalid credentials | Rapid repeated `POST /auth/login` attempts with invalid credentials |
| **Status & Response** | All 12 attempts returned `HTTP 401` with no throttling | Attempts 1–5 returned `HTTP 401`; Attempts 6–7 returned `HTTP 429` (`{"error":"too many login attempts"}`) |
