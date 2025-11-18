# Simple FastAPI App

This project is a minimal FastAPI application with one database table (`items`). It uses SQLite for local development.

Quick start (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```


Endpoints:
- `POST /users/` — create a user (JSON body: `email`, optional `name`)
- `GET /users/` — list users
- `GET /users/{id}` — get user by id
- `POST /notifications/` — create a notification (JSON body: `user_id`, `title`, optional `message`)
- `GET /users/{id}/notifications` — list notifications for a user
- `POST /notifications/{id}/read` — mark a notification as read

A SQLite DB file `app.db` will be created in the project root.

Example JSON to create a user:
```json
{ "email": "alice@example.com", "name": "Alice" }
```

Example JSON to create a notification:
```json
{ "user_id": 1, "title": "Welcome", "message": "Thanks for signing up!" }
```
