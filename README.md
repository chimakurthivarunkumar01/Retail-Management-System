# Smart Retail

Smart Retail is an inventory and point-of-sale application for retail stores. It includes a FastAPI backend and a React frontend.

## Features

- User accounts with shop and branch roles
- Product catalog, suppliers, purchase orders, and stock batches
- Point-of-sale billing with first-expiring, first-out (FEFO) stock allocation
- Expiry tracking, reporting, and sales analytics
- Customer-facing product availability lookup
- CSV and Excel import/export for supported workflows

## Requirements

- Python 3.10 or later
- Node.js and npm
- PostgreSQL for a persistent database

## Run locally

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` and `JWT_SECRET_KEY` in `backend/.env`, then run:

```powershell
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

The API documentation is available at `http://localhost:8000/docs`.

To load sample data, run `python -m scripts.seed_demo` from the backend directory.

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The frontend is available at `http://localhost:5173`. Set `VITE_API_BASE_URL` in `frontend/.env` if the backend URL differs from the default.

## Tests

Run backend tests from the project root:

```powershell
python -m pytest backend/app/tests
```

Run frontend tests and create a production build from `frontend`:

```powershell
npm test
npm run build
```

## Deployment

The backend includes a Dockerfile and Render configuration. The frontend is configured for Vercel. Configure the database URL, JWT secret, CORS origins, and frontend API URL in the deployment environment before deploying.
