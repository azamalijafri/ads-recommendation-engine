# GenAI Backend

A FastAPI service that embeds content, builds user profile vectors from interactions, and returns ad recommendations. It uses FAISS vector indexes (articles, ads, users) with HuggingFace embeddings, and integrates with the CRUD backend via HTTP and a lightweight consumer.

## End-to-End Flow

1. **Content Creation/Indexing**

   - CRUD backend inserts articles/ads into Postgres
   - Event published to `content.embed.upsert` queue
   - Consumer normalizes payloads and POSTs to `/embed`
   - `/embed` upserts into FAISS stores (`articles` or `ads`)

2. **Interaction Capture → User Profile**

   - CRUD records article views/dwell times
   - Nightly job calls `/user/update` with interaction data
   - Service builds profile document with:
     - Minimum tag thresholds (5 occurrences, 3000ms dwell)
     - Frequency-weighted tag representation
     - Content blocks capped at 400 chars
     - Full profile capped at 3000 chars

3. **Recommendation Serving**

   - CRUD calls `/ads/recommend` with:
     - `userId` (optional)
     - `contextArticle` (only used when personalization unavailable)
     - `k` (number of recommendations)
   - Service behavior:
     - For new users (no profile): Uses context article if available
     - For established users: Uses personalized profile only
     - Maintains ad rotation history to avoid repeats
     - Scores ads by:
       - Tag relevance to user interests
       - Freshness (newer ads preferred)
       - Frequency distribution (more ads for frequent tags)

4. **Health and Maintenance**
   - `/health` checks index presence
   - `/reset` deletes on-disk stores (dev only)

## Key Components

- API (FastAPI)

  - `POST /embed`: Upsert articles/ads into vector stores from text/metadata or DB-hydrated content.
  - `POST /user/update`: Build and upsert user profile vectors from recent interactions.
  - `POST /ads/recommend`: Return top-k ad IDs using hybrid retrieval + re-ranking.
  - `GET /health`: Shallow liveness/readiness flags (index presence).
  - `POST /reset`: Dev-only index reset.

- Services

  - `services/text.py`: Canonical text builders for articles and ads.
  - `services/user_profile.py`: Profile builder with tunable windows, decay, caps, and evidence thresholds.
  - `services/recommender.py`: Candidate retrieval, freshness/jitter scoring, and topic diversification.
  - `services/vectorstore.py`: Load/save/initialize FAISS stores; upsert texts; expose retriever.

- Data Access

  - `db.py`: Fetch articles/ads by ID(s); hydrate aligned `interaction_ts` and `dwell_ms`.

- Consumer
  - `consumer.py`: Listens to `content.embed.upsert`, normalizes messages, and POSTs to `/embed`.

## Setup

1. Environment (example)

- `.env`
  - `DATABASE_URL=postgres://user:pass@localhost:5432/newsdb`
  - `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`
  - `VECTORSTORE_DIR=./data/vector_store`
  - `GENAI_BASE_URL=http://localhost:9000`
  - `RABBITMQ_URL=amqp://user:pass@localhost:5672`
  - `EMBED_QUEUE=content.embed.upsert`

2. Install

- `pip install -r requirements.txt`
  - Ensure dependencies: `fastapi`, `uvicorn`, `python-dotenv`, `psycopg`, `pydantic`, `requests`, `pika`, `langchain-community`, `langchain-huggingface`, `sentence-transformers`.

3. Run API

- `uvicorn app:app --reload --port 9000`

4. (Optional) Run Consumer

- `python consumer.py` (for event-driven embedding)
