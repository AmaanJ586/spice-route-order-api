# Spice Route Restaurant Order API – Task 1 Baseline

**Intern:** Amaan Jahangir  
**Organisation:** Ezitech Software House  
**Technology:** Cyber Security (Advanced)  
**Project:** API Security Review and Detection Pipeline for Spice Route Restaurant's Order API[cite: 4]

## Scope Note
This API is a local lab baseline built for security review, testing, and detection rule development. I will only run and test this API on my own isolated local lab machine using synthetic sample data—never against live systems, real restaurants, or real people[cite: 4].

## Sample Data Notice
All menu items, table orders, and reservations are fictional generated sample data created locally by `app/seed.py`. No real customer names, contact details, payment records, or live restaurant data are used[cite: 4].

## Endpoints
- `GET /health` – Service health check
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
python3 app/seed.py
python3 app/app.py
```

The API listens on `http://127.0.0.1:5000`[cite: 4].
