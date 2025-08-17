# CRUD Backend

A lightweight backend powering a prototype content + ads recommendation system. It exposes user auth, article CRUD, and ads retrieval, ingests user interactions, maintains user profile vectors, and coordinates with a GenAI service for recommendations.

## Features

- Auth
  - Signup/login with hashed passwords (bcrypt) and JWT issuance.
  - Soft authentication middleware to attach user context without blocking anonymous traffic.
- Articles
  - Paginated listing, single fetch, and creation endpoint.
  - On create, publishes an “embed upsert” event so the content is indexed for semantic retrieval.
- Ads
  - Fetches relevant ads by delegating ranking to a GenAI recommender service.
  - Hydrates IDs to full DB rows and optionally caches per-user results in Redis.
  - Incorporates rotation and diversity in the GenAI layer (via the GenAI service).
- Interactions
  - API endpoint receives user view events.
  - A separate consumer persists them to Postgres with normalization and safety caps.
- Profiles & Cron
  - Nightly job aggregates recent interactions per user and updates profile vectors in the GenAI service.
  - Manual trigger script to run the refresh on demand.
- Seed
  - Seeds articles and ads, and publishes embedding jobs for indexing.

## Architecture

- HTTP Server (Express)
  - Routes: `/auth`, `/articles`, `/ads`, `/interactions`
  - Middlewares: CORS, JSON body parsing, soft auth
- Data Stores
  - Postgres (tables: `users`, `articles`, `ads`, `user_interactions`)
  - Redis (optional short-lived cache for ad IDs per user)
- Messaging
  - RabbitMQ queues:
    - `content.embed.upsert`: content/ads embedding index updates
    - `events.user.view`: user interactions sink for the consumer
- GenAI Service
  - `POST /ads/recommend`: returns ad IDs for a user/context
  - `POST /user/update`: updates user profile vectors from interaction history

## Data Flow

1. Content ingestion

- `POST /articles` inserts an article into Postgres.
- Publishes `content.embed.upsert` with normalized text (title + content + tags) for embedding/indexing.

2. Ads retrieval

- `GET /ads` reads userId (via softAuth) and optional `contextArticleId`.
- Calls GenAI `/ads/recommend` with `{ userId, contextArticleId, k }`.
- Resolves returned IDs to DB rows; optionally caches the ID list in Redis (short TTL).

3. Interaction capture

- Frontend posts `/interactions` when a user views an article (includes `articleId`, optional `ts`, and `dwell_ms`).
- API publishes `events.user.view`.
- Consumer reads `events.user.view`, validates/clamps fields, inserts into `user_interactions` with `created_at=to_timestamp(ts)`.

4. Profile refresh

- Nightly cron selects distinct users active in the last N days.
- Loads last M interactions, shapes payload `[{ id, ts, dwell_ms }]`, calls GenAI `/user/update`.
- GenAI maintains a user profile vector used by `/ads/recommend`.

## Key Modules

- Server bootstrap
  - Initializes messaging before listening.
  - Mounts routes and starts HTTP server.
- Auth routes
  - `POST /auth/signup` stores user with bcrypt hash.
  - `POST /auth/login` returns JWT; use `Authorization: Bearer <token>`.
- Soft auth middleware
  - Attaches `req.user` if a valid token is present; never blocks anonymous requests.
- Articles routes
  - `GET /articles` with pagination (`limit`, `offset`).
  - `GET /articles/:id` fetch by id.
  - `POST /articles` creates content and publishes embed-upsert to reindex.
- Ads routes
  - `GET /ads?contextArticleId=<uuid>&k=4` delegates ranking to GenAI; hydrates IDs to rows; optional Redis cache.
- Interactions consumer
  - Listens to `events.user.view`, persists validated events to Postgres, clamps `dwell_ms` to [0, 2h].
- Nightly user vectors
  - Aggregates recent interactions and calls GenAI `/user/update`. Manual trigger script provided.
- Seed script
  - Inserts sample articles and ads; publishes embed-upsert for indexing.

## Environment

Set via your config module (e.g., `.env`):

- `DATABASE_URL=postgres://user:pass@localhost:5432/app`
- `RABBITMQ_URL=amqp://guest:guest@localhost:5672`
- `REDIS_URL=redis://localhost:6379/0`
- `JWT_SECRET=change-me`
- `GENAI_URL=http://localhost:7000`
- `PORT=3000` (if applicable)

## Running Locally

1. Install dependencies

- `npm install`

2. Start dependencies

- Postgres with schema (tables: `users`, `articles`, `ads`, `user_interactions`)
- RabbitMQ broker
- Redis (optional but recommended)

3. Seed initial data

- `npx ts-node src/seed/seed.ts`

4. Start server

- `npm run dev` (or `npx ts-node src/server.ts`)

5. Start interactions consumer (separate process)

- `npx ts-node src/consumers/runInteractions.ts`

6. Run nightly refresh (manual)

- `npx ts-node src/cron/triggerUserVectorRefresh.ts`
