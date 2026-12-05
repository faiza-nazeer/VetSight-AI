"""End-to-end check of the authentication API, using only the Python standard library.

1. Start the backend (uvicorn app.main:app --reload) with DEV_SHOW_OTP=true in .env
2. In a second terminal run:   python -m scripts.smoke_test
It creates a test farmer and a test vet (random emails), so it can be run many times.
"""

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

# Port 8001 = auth backend in the integrated project. Override: set API_BASE=http://localhost:8000/api/v1
BASE = os.getenv("API_BASE", "http://localhost:8001/api/v1")
failures = 0


def call(method: str, path: str, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or b"{}")


def check(label: str, condition: bool, extra=""):
    global failures
    print(("PASS  " if condition else "FAIL  ") + label + (f"   {extra}" if not condition else ""))
    if not condition:
        failures += 1


def code_of(body) -> str:
    detail = body.get("detail")
    return detail.get("code", "") if isinstance(detail, dict) else ""


def main():
    run = uuid.uuid4().hex[:8]
    farmer_email = f"farmer_{run}@example.com"
    vet_email = f"vet_{run}@example.com"
    password = "Test12345"

    status, body = call("GET", "/health")
    check("health endpoint", status == 200, body)

    # ---- farmer signup ----
    reg = {"role": "farmer", "firstName": "Ali", "lastName": "Khan", "email": farmer_email,
           "phone": "03001234567", "region": "Lahore", "password": password}
    status, body = call("POST", "/auth/register", reg)
    check("farmer register returns expiresInSeconds", status == 200 and body.get("expiresInSeconds") == 300, body)
    otp = body.get("demoOtp")
    if not otp:
        print("\nNo demoOtp in the response. Set DEV_SHOW_OTP=true in .env and restart the server.")
        sys.exit(1)

    status, body = call("POST", "/auth/register", {**reg, "role": "store"})
    check("role 'store' is rejected", status == 422 and code_of(body) == "invalid_input", body)

    status, body = call("POST", "/auth/verify-otp", {"email": farmer_email, "otp": "000000" if otp != "000000" else "111111"})
    check("wrong OTP -> otp_invalid", status == 400 and code_of(body) == "otp_invalid", body)

    status, body = call("POST", "/auth/login", {"email": farmer_email, "password": password})
    check("login before verification fails", status == 401 and code_of(body) == "invalid_credentials", body)

    status, body = call("POST", "/auth/verify-otp", {"email": farmer_email, "otp": otp})
    check("correct OTP returns token and user", status == 200 and "token" in body and body["user"]["role"] == "farmer", body)
    check("password hash is never returned", "passwordHash" not in json.dumps(body))
    token = body.get("token")

    status, body = call("POST", "/auth/register", reg)
    check("register with existing email -> email_exists", status == 409 and code_of(body) == "email_exists", body)

    # ---- login / me ----
    status, body = call("POST", "/auth/login", {"email": farmer_email, "password": "WrongPassword1"})
    check("wrong password -> invalid_credentials", status == 401 and code_of(body) == "invalid_credentials", body)

    status, body = call("POST", "/auth/login", {"email": farmer_email.upper(), "password": password})
    check("login works (email is case-insensitive)", status == 200 and "token" in body, body)
    token = body.get("token", token)

    status, body = call("GET", "/auth/me", token=token)
    check("GET /auth/me", status == 200 and body.get("email") == farmer_email, body)

    status, body = call("GET", "/auth/me")
    check("GET /auth/me without token -> 401", status == 401, body)

    status, body = call("PATCH", "/users/me", {"name": "Ali Updated", "region": "Chiniot"}, token=token)
    check("PATCH /users/me updates name and region",
          status == 200 and body.get("name") == "Ali Updated" and body["location"]["region"] == "Chiniot", body)

    status, body = call("PUT", "/users/me/availability", {"availableSlots": ["2030-01-01T10:00:00Z"]}, token=token)
    check("farmer cannot set vet availability -> 403", status == 403, body)

    status, body = call("GET", "/admin/users", token=token)
    check("farmer cannot open admin endpoints -> 403", status == 403, body)

    status, body = call("POST", "/auth/logout", token=token)
    check("logout", status == 200, body)
    status, body = call("GET", "/auth/me", token=token)
    check("token no longer works after logout", status == 401, body)

    # ---- vet signup (needs approval) ----
    vet = {"role": "vet", "firstName": "Sana", "lastName": "Ahmed", "email": vet_email,
           "phone": "", "region": "Faisalabad", "password": password}
    status, body = call("POST", "/auth/register", vet)
    check("vet register without qualification is rejected", status == 422 and code_of(body) == "invalid_input", body)
    vet["qualification"] = "DVM, UVAS Lahore"
    status, body = call("POST", "/auth/register", vet)
    check("vet register", status == 200, body)
    status, body = call("POST", "/auth/verify-otp", {"email": vet_email, "otp": body.get("demoOtp", "")})
    check("vet verify -> pendingApproval", status == 200 and body.get("pendingApproval") is True, body)
    status, body = call("POST", "/auth/login", {"email": vet_email, "password": password})
    check("pending vet cannot log in -> account_pending", status == 403 and code_of(body) == "account_pending", body)

    print()
    if failures:
        print(f"{failures} check(s) FAILED.")
        sys.exit(1)
    print("All checks passed. (Admin approval of the vet is tested manually, see the guide.)")


if __name__ == "__main__":
    main()