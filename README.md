# Twiggy Genie

AI-assisted food discovery and ordering platform with a React/Vite frontend, FastAPI commerce backend, and Streamable HTTP MCP server. Customers browse 120 restaurants and 3,000 dishes, enforce diet and allergen profiles, chat naturally with Genie, manage a single-restaurant cart, preview orders with one-time confirmation IDs, and track live order stages.

## Live Deployment
- **Frontend (Vercel):** https://twiggy-genie-psi-seven.vercel.app/
- **Backend API (Render):** https://twiggy-genie-4y2h.onrender.com (`/docs`, `/health`)
- **GitHub Repository:** https://github.com/ChandanaNedium/Twiggy-Genie

## Requirements
- Python 3.11+ (tested on Python 3.13)
- Node.js 20.19+ or 22.12+

## Setup & `.env.example`

Environment templates are provided at:
- [`.env.example`](.env.example) (root summary)
- [`backend/.env.example`](backend/.env.example) (`DATABASE_URL`, `MCP_PORT`, `CORS_ORIGINS`, optional `GEMINI_API_KEY`)
- [`frontend/.env.example`](frontend/.env.example) (`VITE_API_URL`)

### Backend (Windows PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```
- API docs: http://127.0.0.1:8000/docs (the database also auto-seeds on startup if empty).

### Frontend (new terminal)
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
- Open the Vite URL printed in the terminal (normally http://localhost:5173).

### MCP Server (optional, third terminal)
```powershell
cd backend
.\.venv\Scripts\python.exe mcp_server.py
```

### Tests & Evaluations
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe evals\run_evals.py
```

## Test Logins & Demo Session
- **One-click Demo Session (no email/password needed):** Click **"Try a demo session instead"** on the sign-in page (calls `POST /api/eval/token` with the selected city, diet, allergens, budget, and optional address).
- **Create Your Own Account:** Switch to **Create account**, enter any name, email, and 8+ character password, or call `POST /api/auth/signup` and `POST /api/auth/login` directly.
- **Example Evaluation / API Token Payload (`POST /api/eval/token`):**
  ```json
  {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Bengaluru",
    "budget": 500,
    "address": "12 MG Road"
  }
  ```

## Feature Status

| Area | Status | Notes |
| --- | --- | --- |
| Auth & Food Profiles | Working | Signup, login, bearer-token auth, demo session (`/api/eval/token`), allergen normalization, city/diet/budget/address updates |
| Restaurants & Menus | Working | 120 restaurants & 3,000 dishes across 6 cities; search, cuisine/veg/Jain/safe filters, single-restaurant cart conflict prompt |
| Genie Chatbot (SSE & REST) | Working | Streaming `/api/chat/stream` + `/api/chat`, natural dish/cuisine/budget/ETA matching, spelling & unavailable-item fallbacks, interactive dish cards & quick replies |
| Safety Guardrails | Working | Backend-enforced diet (`veg`, `jain`, `eggetarian`, `nonveg`) & allergen checks on search, cart add, preview, and order placement; ₹2,000+ explicit confirmation |
| Cart & Order Lifecycle | Working | Live cart edits, one-time expiring `confirmation_id` + cart fingerprint, 5-stage live order tracker (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`), early cancellation |
| MCP Server | Working | `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order` over Streamable HTTP |
| Paid LLM / Payments | Not enabled | Uses deterministic intent engine (`$0.00` LLM cost) and simulated order progression rather than external LLM APIs or live payment gateways |

## AI Usage Log
- **Runtime Agent Design:** Genie runs a deterministic intent, entity, and safety-rule engine (`backend/services/agent.py`) backed by the shared commerce policy layer (`backend/services/commerce.py`), keeping runtime LLM API cost at `$0.00` and passing `25/25` intents (`1.0` task success rate, `0` constraint violations) in `backend/evals/run_evals.py` plus `40/40` intent checks in `backend/data/intents.json`.
- **AI Coding Assistance:** AI coding assistance was used during development to debug the React markdown white-screen regression, expand Genie's natural-language handling (unavailable items, spelling variants, quick replies, interactive dish cards, live order polling), add interactive end-to-end tests (`backend/tests/test_chatbot_interactive.py`), harden Vercel/Render CORS configuration, and verify `pytest`, `oxlint`, `vite build`, and live deployment endpoints. All code, prompts, and tests were reviewed and verified locally and on the live deployment.

## Notes
- Dish identifiers are internal references. Customers can add dishes from menu cards or use dish names in Genie chat.
- Diet/allergen checks are performed by the backend before items are added and again during order preview. Ingredient data must be accurate; cross-contamination cannot be guaranteed by this demo.
- Keep real credentials in local `.env` files only. Never commit secrets or local database files.
