import json
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:5000"


def send_request(method, path, body=None, token=None):
    headers = {}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            payload = resp.read().decode("utf-8", errors="replace")
            return resp.status, payload
    except urllib.error.HTTPError as err:
        payload = err.read().decode("utf-8", errors="replace")
        return err.code, payload


def print_check(title, method, path, status, payload):
    print(f"=== {title} ===")
    print(f"Request: {method} {path}")
    print(f"Status:  {status}")
    print(f"Body:    {payload}\n")


def main():
    # 1. Missing auth check on GET /orders (previously 200 anonymous)
    status, body = send_request("GET", "/orders")
    print_check("1. Missing Auth on GET /orders", "GET", "/orders", status, body)

    # 2. IDOR check on GET /orders/3 as guest_a (previously 200 returning guest_b's order)
    status, body = send_request("GET", "/orders/3", token="token-guest_a")
    print_check("2. IDOR on GET /orders/3 as guest_a", "GET", "/orders/3", status, body)

    # 3. Injection / malformed payload check on POST /orders (previously 500 debug trace)
    inj_payload = {
        "table_code": "T-01 OR 1=1",
        "guest_label": "Guest' OR 1=1-- <script>alert(1)</script>",
        "item_id": 5,
        "quantity": 1,
    }
    status, body = send_request("POST", "/orders", body=inj_payload, token="token-guest_a")
    print_check("3. Injection Payload on POST /orders", "POST", "/orders", status, body)

    # 4. Rate limit check on POST /auth/login (previously all 401 without 429)
    print("=== 4. Rate Limit Burst on POST /auth/login ===")
    for i in range(1, 8):
        st, resp_body = send_request(
            "POST",
            "/auth/login",
            body={"username": "guest_a", "password": "wrong"},
        )
        print(f"Attempt {i} -> HTTP {st}: {resp_body}")
    print()


if __name__ == "__main__":
    main()
