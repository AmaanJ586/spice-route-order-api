# Spice Route Restaurant Order API – Task 1 Baseline

**Intern:** Amaan Jahangir  
**Organisation:** Ezitech Software House  
**Technology:** Cyber Security (Advanced)  
**Project:** API Security Review and Detection Pipeline for Spice Route Restaurant's Order API

## Scope Note
This API is a local lab baseline built for security review, testing, and detection rule development. I will only run and test this API on my own isolated local lab machine using generated sample data—never against live systems, real restaurants, or real people.

## Sample Data Notice
All menu items, table orders, and reservations are synthetic sample records generated locally by `app/seed.py`. No real customer names, contact details, payment records, or live restaurant data are used.

## Endpoints
- `GET /health` – Service health check
- `POST /auth/login` – Authenticate sample user and issue bearer token
- `GET /menu` – List seeded menu items
- `GET /orders` – List existing sample orders
- `POST /orders` – Create a new sample order (`table_code`, `guest_label`, `item_id`, `quantity`)
- `GET /orders/<int:order_id>` – Fetch a specific order by ID
- `GET /reservations` – List existing sample reservations
- `POST /reservations` – Create a new sample reservation (`table_code`, `guest_label`, `party_size`, `slot_time`)

## How to Start Locally (Inside Isolated Lab)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements.txt
python app/seed.py
python app/app.py
```

The API listens on `http://127.0.0.1:5000`.

## Task 2 Findings
- Findings Report: [findings-task-2.md](findings-task-2.md)
- **Testing Scope:** All authentication, token, IDOR, injection, and rate-limit tests were run strictly on my own isolated local lab machine using synthetic sample data only.

## Task 3 Fixes & Verification Check Script
- Before/After Report: [findings-task-3.md](findings-task-3.md)
- **How to Run the Check Script:** With the local Flask API running (`python3 app/app.py`) on `http://127.0.0.1:5000`, open a second terminal in the project root and run:
  ```bash
  python3 scripts/verify_task3.py
  ```
- **Scope Note:** All remediation fixes and verification checks run strictly on the local isolated lab machine using synthetic sample data only.

## Task 4: Detection Rules & CI
- **Detection Script:** [scripts/detect_attacks.py](scripts/detect_attacks.py) — parses API request logs to detect brute-force login bursts, unauthorized/IDOR order access patterns, and `POST /orders` input anomalies
- **Log Samples:** [logs/sample_normal.log](logs/sample_normal.log) and [logs/sample_attack.log](logs/sample_attack.log) (synthetic sample data only)
- **GitHub Actions Workflow:** [.github/workflows/security-checks.yml](.github/workflows/security-checks.yml) — runs `scripts/verify_task3.py` and `scripts/detect_attacks.py` on pushes and pull requests to `main`
- **Tuning & False Positives:** [false-positive-note.md](false-positive-note.md) — documents rate/count thresholds tuned so normal sample traffic stays quiet while attack samples trigger alerts
- **How to Run Locally:**
  ```bash
  python3 scripts/detect_attacks.py logs/sample_normal.log
  python3 scripts/detect_attacks.py logs/sample_attack.log
  ```
- **Scope Note:** All detection rules, log samples, and CI checks run strictly on synthetic sample data in an isolated local lab / CI test environment with no live systems or real user data.
