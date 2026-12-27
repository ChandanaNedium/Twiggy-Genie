# Twiggy Genie Architecture

## System overview

```mermaid
flowchart LR
  U[User] --> W[React Genie Web App]
  W -->|Bearer token + SSE/JSON| API[FastAPI Commerce API]
  C[Claude / Cursor / MCP Inspector] -->|Streamable HTTP + Bearer token| MCP[Twiggy MCP Server]
  MCP --> S[Shared Commerce Services]
  API --> S
  S --> DB[(SQLite local / PostgreSQL production)]
  D[120 restaurants + 3000 dishes + 40 intents] --> SEED[Dataset Seeder]
  SEED --> DB
  API --> AG[Genie Intent Handler]
  AG --> S
```

## Trust boundaries

- Browser and MCP clients are untrusted. Every protected call authenticates a bearer token.
- The user identity is derived from the token, never from a user ID supplied in tool arguments.
- Restaurant descriptions and all dataset strings are data only. No code path treats them as agent instructions.
- Diet/allergen and order-confirmation checks live in the backend commerce service, not solely in the UI or agent prompt.

## Order confirmation sequence

```mermaid
sequenceDiagram
  participant User
  participant Genie
  participant Commerce
  participant DB
  User->>Genie: Request food
  Genie->>Commerce: search / add items
  Commerce->>DB: Verify profile, allergen, diet, open status
  User->>Genie: Preview order
  Genie->>Commerce: preview_order
  Commerce->>DB: Store user-scoped, expiring confirmation ID + cart fingerprint
  Commerce-->>Genie: Preview + confirmation ID
  Genie-->>User: Show total and ask YES
  User->>Genie: YES
  Genie->>Commerce: place_order(confirmation_id)
  Commerce->>DB: Revalidate owner, expiry, unused ID, cart fingerprint, profile and restaurant
  Commerce-->>Genie: Order ID + PLACED
```

## Data model

- `restaurants` and `dishes`: seeded catalog with original IDs.
- `users` and `auth_tokens`: profile and hashed bearer-token records.
- `cart_items`: one row per user/dish, with a uniqueness constraint.
- `orders` and `order_items`: immutable order snapshot plus simulator state.
- `order_confirmations`: one-time user-scoped confirmation ID, expiry, total and cart fingerprint.

## Order lifecycle

`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`

The simulator advances stages via `/api/orders/{id}/simulate`; tracking also computes an elapsed-time status. Cancellation is allowed only while the order is still `PLACED` or `ACCEPTED`.

## Key implementation choices & trade-offs

- **SQLite locally vs. PostgreSQL in production:** SQLite keeps local setup zero-config and auto-seeds on startup; setting `DATABASE_URL` switches to PostgreSQL for multi-worker persistence. Trade-off: Render's free web service filesystem resets between deploys/sleeps when using local SQLite without managed PostgreSQL.
- **Deterministic planner vs. hosted LLM:** The current Genie planner (`services/agent.py`) is deterministic for `$0.00` cost, sub-50ms latency, and zero prompt-injection drift. Trade-off: out-of-vocabulary phrasing relies on category-affinity fallbacks rather than open-ended LLM reasoning, though a tool-calling model can be swapped in without moving policy enforcement out of `services/commerce.py`.
- **Separate MCP server process:** Running `mcp_server.py` separately from the FastAPI app keeps Streamable HTTP MCP transport isolated while sharing the exact same database models and commerce safety functions (`is_safe_dish`, `add_item`, `preview`, `place`).
- **One-time order confirmation & single-restaurant cart:** Enforcing `OrderConfirmation` fingerprints (5-minute expiry, single-use) and one restaurant per cart prevents stale totals, multi-restaurant ETA conflicts, and duplicate submissions, at the cost of requiring a cart clear before switching restaurants.
