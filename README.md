# ChronoFlow

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[test]"
docker compose up -d
$env:DATABASE_URL='postgresql+psycopg://chronoflow:chronoflow@localhost:5432/chronoflow'
python -m chronoflow migrate
uvicorn chronoflow.api:app --reload
```

Run tests with `pytest`. Tests use SQLite as a fast SQLAlchemy test double; production uses PostgreSQL.
