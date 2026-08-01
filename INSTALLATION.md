# Installation

The active application is `backend/ + frontend/`. Root-level Flask modules are
legacy code.

## Windows

1. Start MySQL 8 or XAMPP MySQL.
2. Copy `.env.example` to `.env` and configure the database.
3. Run `setup.bat`.
4. Run `start_backend.bat`.
5. In a second terminal run `start_frontend.bat`.

Use `npm.cmd` rather than `npm` when PowerShell script execution is disabled.

## Manual commands

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\venv\Scripts\python.exe init_db.py
cd frontend
npm.cmd install
npm.cmd start
```

## Checks

- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:5000/api/health`
- Admin: `admin` / `admin123`
- User: `demo` / `demo1234`

These accounts are development fixtures. Replace them before deployment.
