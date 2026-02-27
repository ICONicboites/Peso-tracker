# Personal Financial Control System (Streamlit + SQLite)

A disciplined financial operating system for a student entrepreneur.

## Stack

- Python
- Streamlit
- Pandas
- SQLite

## Project Structure

- `app.py` -> Streamlit UI and dashboard orchestration
- `src/config.py` -> constants and app configuration
- `src/db.py` -> SQLite connection, schema initialization, indexes
- `src/auth.py` -> authentication placeholder (single-user mode now)
- `src/finance_service.py` -> business logic, analytics, CRUD operations
- `.streamlit/config.toml` -> dark theme + Streamlit server defaults
- `requirements.txt` -> dependencies

## Run

1. Create environment
   - `py -m venv .venv`
2. Activate environment
   - `./.venv/Scripts/Activate.ps1`
3. Install dependencies
   - `pip install -r requirements.txt`
4. Start app
   - `streamlit run app.py`

## Key Features

- Transaction CRUD with auto timestamp
- SQLite persistent storage
- Weekly and monthly summaries
- Savings rate and net cashflow metrics
- 7-day rolling expense average
- Budget limits with warning alerts
- Emergency fund target tracker
- Category pie chart + income/expense trend chart
- CSV export
- Multi-user auth-ready architecture placeholder

## Future SaaS Upgrade Notes

- Replace `src/auth.py` placeholder with JWT/session authentication
- Add `organization_id` and role-based access controls
- Move from SQLite to PostgreSQL with migrations (Alembic)
- Add API layer (FastAPI) and keep Streamlit as admin dashboard
- Add background jobs for monthly close reports and anomaly detection
