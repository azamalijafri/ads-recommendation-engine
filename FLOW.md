# End-to-End User Flow

Here's a seamless walkthrough of how data flows through the system - from user login through personalized recommendations.

---

## 1. User Login & Authentication

- **User signs up or logs in** via the client
- **CRUD Backend** validates credentials and manages user records in **PostgreSQL**
- Client receives authentication token

---

## 2. Content Creation & Indexing

- **Author creates content** (article/ad) via client
- **CRUD Backend** saves to **PostgreSQL**
- Message published to **RabbitMQ** (`content.embed.upsert`)
- **Consumer** processes message and sends to **GenAI Backend**
- **GenAI Backend** generates embeddings and upserts into **FAISS**

---

## 3. User Interaction Logging

- **User views article** - event sent to **CRUD Backend**
- Interaction logged in **PostgreSQL** (`user_interactions`)
- Dwell time and timestamps captured

---

## 4. User Profile Building

- **Nightly/on demand**, CRUD Backend sends interactions to `/user/update`
- **GenAI Backend** builds profile with:
  - Minimum thresholds (5 tag occurrences, 3000ms dwell)
  - Frequency-weighted tag representation
  - Content blocks capped at 400 chars
  - Full profile capped at 3000 chars
- Profile vector stored in **FAISS** `users` store

---

## 5. Ad Recommendation Logic

### For New Users (No Profile):

1. If viewing article:
   - Uses **context article** to find relevant ads
   - Scores ads by:
     - Relevance to article tags/content
     - Freshness (newer ads preferred)
2. Otherwise:
   - Returns diverse sampling of recent ads

### For Established Users (Profile Ready):

1. Uses **personalized profile** only (ignores context article)
2. Scores ads by:
   - Relevance to user's frequent tags
   - Freshness boost
   - Tag frequency distribution
3. Maintains rotation history to avoid repeats

### Both Paths:

- **CRUD Backend** checks cache first
- **GenAI Backend** returns ordered ad IDs
- **CRUD Backend** hydrates full ad details
- Client receives recommendations

---

## 6. System Health & Maintenance

- `/health` checks component status
- `/reset` clears vector stores (dev only)
- Comprehensive logging throughout

---

### Cache Behavior

- Ad ID lists cached per user
- Short-lived cache (minutes) to balance freshness and performance

---

## Key Architecture

- **PostgreSQL**: Users, content, interactions
- **FAISS**: Semantic vectors (content + profiles)
- **RabbitMQ**: Decoupled event processing
- **Hybrid Caching**: Fast personalized responses
