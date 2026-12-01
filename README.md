# pocket-oracle

Pocket Oracle: a tiny fortune and dice app with a JSON API.

Run: `python3 server.py` (set PORT to change the port, default 8000).

Endpoints: `GET /api/health`, `GET /api/fortune`, `POST /api/roll` with `{"sides":6,"count":2}`.
