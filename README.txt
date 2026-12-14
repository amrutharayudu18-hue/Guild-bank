# UOI Guild Bank — K:2087

A small private ledger/dashboard for manually tracking guild resource requests and transfers.
It does **not** connect to Lords Mobile, automate gameplay, collect passwords/tokens, or send resources.

## Run locally (Windows)

1. Install Python 3.11+ from https://www.python.org/downloads/ and enable "Add Python to PATH".
2. Open Command Prompt in this folder.
3. Run:
   ```
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   set ADMIN_PASSWORD=choose-a-long-unique-password
   set SECRET_KEY=replace-this-with-a-long-random-secret
   py app.py
   ```
4. Open http://127.0.0.1:8080 and sign in using ADMIN_PASSWORD.

## Deploy on a cloud VM

This app is a basic Flask app and can be hosted on a Linux VM. For a public deployment:
- Use a currently eligible free-tier VM only; free-tier availability and capacity can change.
- Do not expose Flask's development server directly to the public internet. Put it behind a production WSGI server (e.g. Gunicorn) and HTTPS reverse proxy (e.g. Caddy/Nginx).
- Set strong, unique `ADMIN_PASSWORD` and `SECRET_KEY` as environment variables; never put them in source code.
- Restrict inbound access to your own IP where possible; enable OS updates and firewall.
- Back up `guild_bank.sqlite3` regularly. The database contains guild ledger data.
- Do not add IGG login credentials, access keys, cookies, or OTPs.

A VM provider account and deployment must be created by you. This project does not provision a cloud account or guarantee free 24/7 capacity.

## Usage

1. Sign in as the administrator.
2. Add UOI guild member names.
3. Add a request when a member asks for resources.
4. Approve/reject requests in the dashboard. Approval is only a record; it does not send resources.
5. After you manually send/receive resources in-game, record the transfer. Balances update in the ledger.
