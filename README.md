# Spice Route Restaurant Order API – Security Review & Detection Handover

**Intern:** Amaan Jahangir 
**Organisation:** Ezitech Software House 
**Technology:** Cyber Security (Advanced)
**Project:** API Security Review and Detection Pipeline for Spice Route Restaurant's Order API

> **Handover Quick Links:**
> - **Continuous Monitoring Playbook:** [monitoring-playbook.md](monitoring-playbook.md)
> - **2–3 Minute Demo Recording:** [spice-route-order-api-demo.mp4](spice-route-order-api-demo.mp4)

## Scope & Sample Data Notice
This repository is a local lab security review and monitoring handover for Spice Route Restaurant's sample order API. All tests, log samples, detection rules, and CI checks run strictly on synthetic sample data in an isolated local lab or CI environment—never against live systems, real restaurants, or real people.

## Repository Artifacts
- [app/app.py](app/app.py) — Hardened Flask API (token auth, order ownership checks, parameterized SQLite queries, input validation, rate limiting, and request logging)
- [app/seed.py](app/seed.py) — Synthetic database seed script
- [scripts/verify_task3.py](scripts/verify_task3.py) — Verification check script testing auth, IDOR, injection payloads, and rate limits
- [scripts/detect_attacks.py](scripts/detect_attacks.py) — Log-based detection rules script
- [logs/sample_normal.log](logs/sample_normal.log) & [logs/sample_attack.log](logs/sample_attack.log) — Sample normal and attack request logs
- [.github/workflows/security-checks.yml](.github/workflows/security-checks.yml) — GitHub Actions workflow running security checks and detection rules
- [findings-task-2.md](findings-task-2.md) & [findings-task-3.md](findings-task-3.md) — Findings and before/after remediation reports
- [false-positive-note.md](false-positive-note.md) — Detection rule tuning and false-positive notes
- [monitoring-playbook.md](monitoring-playbook.md) — Continuous monitoring and response playbook

## 1. Setup (Isolated Local Lab)
```bash
git clone [https://github.com/AmaanJ586/spice-route-order-api.git](https://github.com/AmaanJ586/spice-route-order-api.git)
cd spice-route-order-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements.txt
python3 app/seed.py
```

## 2. Run the API
```bash
python3 app/app.py
```
The API listens on `http://127.0.0.1:5000` (`debug=False`).

## 3. Run Security & Detection Tests
With the API running in one terminal, run the Task 3 verification script in a second terminal:
```bash
python3 scripts/verify_task3.py
```

Run the detection rules against both sample logs:
```bash
python3 scripts/detect_attacks.py logs/sample_normal.log
python3 scripts/detect_attacks.py logs/sample_attack.log
```

## 4. Monitoring & CI
- **Live Request Log:** Runtime requests are appended to `app/api_requests.log` (ignored by Git via `.gitignore`).
- **Playbook:** Follow [monitoring-playbook.md](monitoring-playbook.md) for rule definitions, alert meanings, first-response actions, and threshold tuning.
- **GitHub Actions:** `.github/workflows/security-checks.yml` runs `scripts/verify_task3.py` and `scripts/detect_attacks.py` on pushes and pull requests to `main`, expecting normal traffic to pass and attack samples to trigger alerts.
