from collections import defaultdict, deque
from datetime import datetime
import argparse
import re
import sys

BRUTE_FORCE_THRESHOLD = 5
BRUTE_FORCE_WINDOW_SEC = 10.0

IDOR_PROBE_THRESHOLD = 3
IDOR_PROBE_WINDOW_SEC = 30.0

ORDER_ID_RE = re.compile(r"^/orders/\d+$")


def parse_line(line):
    parts = line.strip().split()
    if len(parts) < 2:
        return None
    try:
        ts = datetime.fromisoformat(parts[0])
    except ValueError:
        return None

    fields = {"ts": ts}
    for token in parts[1:]:
        if "=" in token:
            k, v = token.split("=", 1)
            fields[k] = v
    return fields


def run_rules(log_path):
    alerts = []
    login_failures_by_ip = defaultdict(deque)
    guest_order_reads = defaultdict(deque)

    with open(log_path, "r", encoding="utf-8") as f:
        for line_num, raw_line in enumerate(f, start=1):
            rec = parse_line(raw_line)
            if not rec:
                continue

            ts = rec["ts"]
            ip = rec.get("ip", "unknown")
            method = rec.get("method", "")
            path = rec.get("path", "")
            status = rec.get("status", "")
            actor = rec.get("actor", "anonymous")

            # Rule 1: Brute-force login attempts (5+ 401s within 10s from same IP)
            if method == "POST" and path == "/auth/login" and status == "401":
                q = login_failures_by_ip[ip]
                q.append(ts)
                while q and (ts - q[0]).total_seconds() > BRUTE_FORCE_WINDOW_SEC:
                    q.popleft()
                if len(q) >= BRUTE_FORCE_THRESHOLD:
                    alerts.append(
                        f"[ALERT:BRUTE_FORCE] line={line_num} ip={ip} count={len(q)} in {BRUTE_FORCE_WINDOW_SEC}s"
                    )

            # Rule 2: Unauthenticated 200 on orders or repeated guest /orders/<id> reads (IDOR signal)
            if (path == "/orders" or ORDER_ID_RE.match(path)) and status == "200":
                if actor == "anonymous":
                    alerts.append(
                        f"[ALERT:UNAUTH_ORDER_ACCESS] line={line_num} ip={ip} method={method} path={path} status=200"
                    )
                elif actor.startswith("guest_") and ORDER_ID_RE.match(path):
                    q = guest_order_reads[actor]
                    q.append(ts)
                    while q and (ts - q[0]).total_seconds() > IDOR_PROBE_WINDOW_SEC:
                        q.popleft()
                    if len(q) >= IDOR_PROBE_THRESHOLD:
                        alerts.append(
                            f"[ALERT:POTENTIAL_IDOR] line={line_num} actor={actor} count={len(q)} in {IDOR_PROBE_WINDOW_SEC}s path={path}"
                        )

            # Rule 3: Injection / malformed payload rejected or causing server error on POST /orders
            if method == "POST" and path == "/orders" and status in {"400", "500"}:
                alerts.append(
                    f"[ALERT:ORDER_INPUT_ANOMALY] line={line_num} ip={ip} actor={actor} status={status}"
                )

    return alerts


def main():
    parser = argparse.ArgumentParser(description="Detect attack patterns in API request logs.")
    parser.add_argument("logfile", help="Path to request log file")
    args = parser.parse_args()

    alerts = run_rules(args.logfile)
    if alerts:
        for alert in alerts:
            print(alert)
        sys.exit(1)

    print(f"OK: No attack alerts triggered for {args.logfile}")
    sys.exit(0)


if __name__ == "__main__":
    main()
