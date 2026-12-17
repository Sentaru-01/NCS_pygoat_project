"""Intentionally vulnerable training application (DO NOT DEPLOY).

Purpose: give Bandit / pip-audit / Trivy deterministic, documented findings
so the DevSecOps pipeline can be evaluated in PROJECT_CONTEXT_PYGOAT.md.
Every flaw below is catalogued in docs/EXPECTED_FINDINGS.md (#VULN-xx).
"""
import hashlib
import os
import pickle
import random
import sqlite3
import subprocess
import xml.etree.ElementTree as ET

import requests
from flask import Flask, request

app = Flask(__name__)

# VULN-01 (Bandit B105): hardcoded secrets in source code.
app.config["SECRET_KEY"] = "devsecops-training-secret-do-not-use-in-prod"
ADMIN_PASSWORD = "admin12345"


@app.route("/healthz")
def healthz():
    return {"status": "ok", "version": os.getenv("APP_VERSION") or "dev"}


def get_db():
    return sqlite3.connect("app.db")


@app.route("/")
def index():
    # VULN-02: reflected XSS (no escaping) -- expected Bandit FALSE NEGATIVE.
    name = request.args.get("name", "guest")
    return f"<h1>Hello {name}</h1><p>PyGoat DevSecOps PoC</p>"


@app.route("/user")
def user():
    # VULN-03 (Bandit B608): SQL injection via string formatting.
    uid = request.args.get("id", "1")
    cur = get_db().cursor()
    cur.execute("SELECT * FROM users WHERE id = '%s'" % uid)
    return str(cur.fetchall())


@app.route("/redirect")
def redirect():
    # VULN-04: open redirect -- expected Bandit FALSE NEGATIVE.
    target = request.args.get("next", "/")
    return f"<script>location.href='{target}'</script>"


@app.route("/eval")
def eval_route():
    # VULN-05 (Bandit B307): eval() on user input -> RCE.
    expr = request.args.get("expr", "1+1")
    return str(eval(expr))  # noqa: S307 - intentional training flaw


@app.route("/ping")
def ping():
    # VULN-06 (Bandit B602/B605): shell command injection.
    host = request.args.get("host", "localhost")
    out = subprocess.getoutput(f"ping -c 1 {host}")
    return out


@app.route("/run")
def run_cmd():
    # VULN-07 (Bandit B602): subprocess with shell=True on user input.
    cmd = request.args.get("cmd", "id")
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return proc.stdout


@app.route("/load")
def load_session():
    # VULN-08 (Bandit B301): unsafe pickle deserialization of user data.
    blob = request.args.get("data", "")
    obj = pickle.loads(blob.encode("latin1"))
    return str(obj)


@app.route("/fetch")
def fetch():
    # VULN-09 (Bandit B501): TLS verification disabled.
    url = request.args.get("url", "https://example.com")
    resp = requests.get(url, verify=False, timeout=5)
    return resp.text


@app.route("/token")
def token():
    # VULN-10 (Bandit B311): predictable PRNG used for a security token.
    return str(random.randint(100000, 999999))


@app.route("/hash")
def hash_pw():
    # VULN-11 (Bandit B324): fast unsalted MD5 for password hashing.
    pw = request.args.get("password", "")
    return hashlib.md5(pw.encode()).hexdigest()


@app.route("/parse")
def parse_xml():
    # VULN-12 (Bandit B314): unsafe XML parser (XXE-prone example).
    data = request.args.get("xml", "<root>test</root>")
    root = ET.fromstring(data)
    return root.text or ""


@app.route("/login")
def login():
    # VULN-13 (Bandit B106): hardcoded password compared in code.
    password = request.args.get("password", "")
    return "ok" if password == "s3cr3t-training-password" else "denied"


@app.route("/config")
def config_route():
    # VULN-14 (Bandit B201 when run below): Flask debug is enabled.
    return str(app.config.get("DEBUG"))


def checksum_cache_key(data: bytes) -> str:
    """Cache-key checksum only (not security-sensitive).

    VULN-FP1: candidate FALSE POSITIVE - Bandit B324 fires on md5(),
    although the digest is never used for passwords/signatures.
    """
    return hashlib.md5(data).hexdigest()  # noqa: S324


def run_fixed_diagnostic(name: str) -> str:
    """Fixed diagnostic: constant argv list, no shell, no user input.

    VULN-FP2: candidate FALSE POSITIVE - Bandit B603/B607 may flag any
    subprocess call even when argv is a constant list and shell=False.
    """
    proc = subprocess.run(["echo", name], shell=False, capture_output=True, text=True, timeout=5)
    return proc.stdout


if __name__ == "__main__":
    # VULN-14 (Bandit B201 severity MEDIUM): Werkzeug debugger in a server.
    app.run(host="0.0.0.0", port=5000, debug=True)
