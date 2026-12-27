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

## Key implementation choices

- SQLite keeps local setup simple; `DATABASE_URL` switches to PostgreSQL for deployment.
- The MCP server runs separately on its own HTTP process but shares the same database and commerce safety functions with the REST API.
- The current Genie planner is deterministic for reproducibility. It can be replaced/augmented with a tool-calling model without moving policy enforcement out of the commerce layer.
