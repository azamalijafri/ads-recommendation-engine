# CRUD Backend

A lightweight backend powering a prototype content + ads recommendation system. It exposes user auth, article CRUD, and ads retrieval, ingests user interactions, maintains user profile vectors, and coordinates with a GenAI service for recommendations.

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
- Redis

3. Seed initial data

- `npm run seed`

4. Start server

- `npm run dev` (or `npx ts-node src/server.ts`)

5. Start interactions consumer (separate process)

- `npm run consumer:interactions`

6. Run nightly refresh (manual)

- `npm run cron:user-vectors`
