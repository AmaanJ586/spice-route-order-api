# Continuous Monitoring Playbook – Spice Route Restaurant Order API

**Intern:** Amaan Jahangir  
**Project:** Spice Route Restaurant Order API  
**Scope Note:** This playbook applies to the local lab/sample Spice Route Restaurant Order API (`http://127.0.0.1:5000`) and CI pipeline using synthetic sample data only. No live systems or real customer data are involved.

---

## Roles & Responsibilities
- **On-Call Security / AppSec Reviewer (First Responder):** Reviews triggered alerts from `scripts/detect_attacks.py` or GitHub Actions CI, checks `app/api_requests.log`, and verifies whether requests were blocked (`401` / `403` / `400` / `429`) or succeeded (`200` / `201`).
- **API Maintainer / Backend Developer:** Applies code fixes, updates rate limits or validation rules in `app/app.py`, and rotates sample tokens if needed.
- **Detection / CI Maintainer:** Adjusts rule thresholds in `scripts/detect_attacks.py` and documents changes in `false-positive-note.md`.

---

## Rule-by-Rule Monitoring Guide

### 1. Brute-Force Login Rule (`[ALERT:BRUTE_FORCE]`)
- **What It Watches:** Repeated `POST /auth/login` requests returning HTTP `401` from the same source IP (`>= 5` failures within a `10.0`-second window in `scripts/detect_attacks.py`).
- **What the Alert Means:** An automated script or user is guessing credentials rapidly against `/auth/login`. Because `app/app.py` also enforces per-IP login rate limiting (`429`), bursts past the threshold should be throttled.
- **First Response Step:**
  1. Check `app/api_requests.log` for the source IP and timestamps around the alert line.
  2. Confirm subsequent requests returned `429` or `401` rather than `200`.
  3. If testing/lab automation caused the burst, note it; if unexpected, block/throttle the source IP at the reverse proxy/firewall and notify the API maintainer.
- **How to Tune It:** Adjust `BRUTE_FORCE_THRESHOLD` and `BRUTE_FORCE_WINDOW_SEC` in `scripts/detect_attacks.py` (and align with `MAX_LOGIN_ATTEMPTS` in `app/app.py`) if legitimate clients or lab test scripts hit login more frequently.

---

### 2. Order Access & IDOR Rule (`[ALERT:UNAUTH_ORDER_ACCESS]` & `[ALERT:POTENTIAL_IDOR]`)
- **What It Watches:**
  - `[ALERT:UNAUTH_ORDER_ACCESS]`: `GET` or access to `/orders` or `/orders/<id>` with `status=200` and `actor=anonymous`.
  - `[ALERT:POTENTIAL_IDOR]`: `guest_*` actors accessing `/orders/<id>` with `status=200` repeatedly (`>= 3` times within `30.0` seconds).
- **What the Alert Means:** Either unauthenticated order data was returned (`200` without auth) or a guest account is probing multiple order IDs in a short window. With Task 3's auth and ownership checks active, unauthorized order lookups should return `401` or `403`.
- **First Response Step:**
  1. Inspect the log entries for `actor`, `auth_header`, `path`, and `status`.
  2. Verify whether the order ID belongs to that `actor` and whether any cross-user access returned `200` instead of `403`.
  3. Escalate immediately to the API maintainer if any `200` occurs for `actor=anonymous` or for an unowned order ID.
- **How to Tune It:** Tune `IDOR_PROBE_THRESHOLD` and `IDOR_PROBE_WINDOW_SEC` in `scripts/detect_attacks.py` if normal order status polling by a single client exceeds 3 reads per 30 seconds.

---

### 3. Order Input Anomaly Rule (`[ALERT:ORDER_INPUT_ANOMALY]`)
- **What It Watches:** `POST /orders` requests returning HTTP `400` or `500`.
- **What the Alert Means:** A client sent malformed JSON, invalid types/ranges, disallowed characters/SQLi/XSS-like strings in order fields, or triggered a server/database error on order creation.
- **First Response Step:**
  1. Review the corresponding request/log entry for `actor`, `ip`, and HTTP status (`400` vs `500`).
  2. Confirm `400` responses rejected bad input cleanly without creating orders or leaking stack traces.
  3. If a `500` appears, escalate to the API maintainer right away to inspect error handling and database state.
- **How to Tune It:** Narrow or widen watched status codes (`400` vs `500`) in `scripts/detect_attacks.py` if benign UI validation errors create noise while keeping `500` errors high priority.
