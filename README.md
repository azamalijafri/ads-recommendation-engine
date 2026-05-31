# Ads Recommendation Engine

A news platform that recommends relevant ads based on what users read. When you browse an article about cricket, you'll see cricket-related ads — and over time, the system learns your interests and personalizes suggestions.

Built as three services that work together:

- **Client** (`client/`) — React frontend for browsing articles and viewing ads
- **Server** (`server/`) — Node.js API handling auth, content, and user interactions
- **GenAI** (`genai/`) — Python service that embeds content into vectors and recommends ads using FAISS similarity search

Content (articles and ads) gets converted to vector embeddings using HuggingFace's `all-MiniLM-L6-v2` model. When a user reads an article, the system finds ads with similar vectors. For logged-in users, it builds a profile from their reading history and personalizes recommendations accordingly.

## Prerequisites

Before running this project, ensure the following are installed and running on your system:

### Language Runtimes
- **Node.js** >= 18.x (recommend 20 LTS) — for `server/` and `client/`
- **Python** >= 3.10, <= 3.12 — for `genai/`

### Infrastructure Services (must be running before startup)
- **PostgreSQL** — database (see `SETUP.md` for installation)
- **Redis** — caching layer (see `SETUP.md`)
- **RabbitMQ** — message broker (see `SETUP.md`)

### OS Packages (Ubuntu/Debian)
```bash
sudo apt install -y postgresql postgresql-contrib rabbitmq-server redis-server build-essential python3-dev python3-venv libpq-dev
```

### Startup Order
1. Start PostgreSQL, Redis, RabbitMQ
2. Start GenAI service (`genai/`)
3. Start Server (`server/`)
4. Start Client (`client/`)

> **Note:** On first run, the embedding model (`all-MiniLM-L6-v2`) downloads ~80 MB of model data, and PyTorch requires ~1–2 GB of disk space.

## Quick Start

```bash
# 1. Server
cd server
npm install
npm run db:schema    # create PostgreSQL tables
npm run seed         # insert sample articles & ads
npm run dev          # starts on port 3000

# 2. GenAI
cd genai
pip install -r requirements.txt
uvicorn app:app --port 9000

# 3. Consumers (run in separate terminals)
cd genai && python consumer.py              # processes embed requests
cd server && npm run consumer:interactions   # saves view events to DB

# 4. Client
cd client
npm install
npm run dev          # starts on port 5173
```

## Setup

See `SETUP.md` for installing PostgreSQL, RabbitMQ, and Redis on Ubuntu.

## Environment

The `.env` files in `server/` and `genai/` contain all configuration (database URLs, ports, secrets). The defaults work for local development — just update the credentials if yours differ.
