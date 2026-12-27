# Twiggy Genie

AI-assisted food discovery and ordering demo with a React/Vite frontend and FastAPI backend. Customers browse restaurant menus, use a food profile for diet/allergen filtering, chat with Genie, manage a cart, preview orders, and track order history.

## Requirements
- Python 3.11+
- Node.js 20.19+ or 22.12+

## Run locally (Windows PowerShell)

### Backend
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python seed.py
uvicorn main:app --reload --port 8000
```
API docs: http://127.0.0.1:8000/docs

### Frontend (new terminal)
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL printed in the terminal (normally http://localhost:5173).

## Notes
- Dish identifiers are internal references. Customers can add dishes from menu cards or use dish names in Genie chat.
- Diet/allergen checks are performed by the backend before items are added and again during order preview. Ingredient data must be accurate; cross-contamination cannot be guaranteed by this demo.
- Genie uses a deterministic intent/rule engine, not a hosted large language model. It supports the implemented food discovery, cart, preview, confirmation, and order workflows; it is not a general-purpose ChatGPT replacement.
- Keep real credentials in local `.env` files only. Never commit secrets or local database files.
