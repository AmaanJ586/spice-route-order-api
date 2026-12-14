# Task 4 False-Positive & Tuning Note

**Intern:** Amaan Jahangir  
**Project:** Spice Route Restaurant Order API  
**Scope Note:** All sample logs, detection rules, and tuning checks were built and tested exclusively on synthetic sample data in an isolated local lab environment.

---

## What Was Tuned and Why

1. **IDOR / Order Lookup Rule (`POTENTIAL_IDOR`):**
   - **Initial behavior:** Alerted on any single `GET /orders/<id>` returning `200` for a `guest_*` user. This caused a false positive on `logs/sample_normal.log` when `guest_a` checked its own order (`/orders/1`).
   - **Tuning applied:** Changed the rule to track repeated `GET /orders/<id>` (`200`) accesses per `guest_*` actor and alert only when `>= 3` occur within a `30`-second window.
   - **Why:** A legitimate guest checking an order once or twice will not trip the rule, whereas rapid enumeration across multiple order IDs is flagged. (Note: once Task 3's `403` ownership fix is active, unauthorized cross-user order reads return `403` rather than `200`.)

2. **Brute-Force Login Rule (`BRUTE_FORCE`):**
   - **Initial behavior:** A single failed login (`401`) could look noisy if treated as an attack.
   - **Tuning applied:** Required `>= 5` `401` responses on `POST /auth/login` from the same IP within `10` seconds.
   - **Why:** Allows occasional human typos while catching automated credential-stuffing or brute-force bursts.

3. **Order Input Anomaly Rule (`ORDER_INPUT_ANOMALY`):**
   - **Tuning applied:** Scoped specifically to `POST /orders` returning `400` or `500` rather than all `400` responses across the API.
   - **Why:** Focuses alerts on order-creation payload validation failures and injection/error anomalies without noise from benign malformed requests on unrelated routes.
