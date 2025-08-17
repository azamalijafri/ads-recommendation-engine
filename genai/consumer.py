"""
Embedding Consumer (RabbitMQ -> GenAI)
--------------------------------------
Processes embedding requests from RabbitMQ and forwards to GenAI service.

Functions:
- normalize_items: Convert payload to standard format
- main: Start consumer and process messages
- handle: Process individual messages
- ts: Generate timestamp for logs
- log: Print timestamped logs

Environment Variables:
- RABBITMQ_URL: RabbitMQ connection URL
- GENAI_BASE_URL: GenAI service URL
- EMBED_QUEUE: Queue name to consume from
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import Any, List, Dict
import pika
import requests

# Configuration from environment
RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://newsapp:newsapp_password@localhost:5672")
GENAI_URL = os.getenv("GENAI_BASE_URL", "http://localhost:9000")
EMBED_QUEUE = os.getenv("EMBED_QUEUE", "content.embed.upsert")

def ts() -> str:
    """Get current UTC timestamp"""
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def log(*args, **kwargs):
    """Print timestamped log message"""
    print(f"[{ts()}]", *args, **kwargs)
    sys.stdout.flush()

def normalize_items(payload: Any) -> List[Dict]:
    """Normalize incoming payload to standard format"""
    if payload is None:
        return []
    if isinstance(payload, list):
        items = payload
    else:
        items = [payload]

    out = []
    for it in items:
        type_ = it.get("type") or it.get("kind")
        id_ = it.get("id") or it.get("entityId")
        if not type_ or not id_:
            continue
        if type_ not in ("article", "ad"):
            continue
        out.append({
            "type": type_,
            "id": id_,
            "text": it.get("text"),
            "metadata": it.get("metadata") or {}
        })
    return out

def handle(ch_: Any, method: Any, properties: Any, body: bytes):
    """Process single RabbitMQ message"""
    recv_ts = ts()
    raw_preview = body[:300].decode("utf-8", errors="replace")
    routing_key = getattr(method, "routing_key", EMBED_QUEUE)
    delivery_tag = getattr(method, "delivery_tag", None)

    try:
        payload = json.loads(body.decode("utf-8"))
        items = normalize_items(payload)

        if not items:
            ch_.basic_ack(delivery_tag=method.delivery_tag)
            return

        start = time.time()
        r = requests.post(f"{GENAI_URL}/embed", json={"items": items}, timeout=30)
        duration_ms = int((time.time() - start) * 1000)

        if 200 <= r.status_code < 300:
            ch_.basic_ack(delivery_tag=method.delivery_tag)
        else:
            ch_.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    except Exception as e:
        ch_.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

def main():
    """Start RabbitMQ consumer and process messages"""
    log("Starting Embedding Consumer service")
    log(f"Connecting to RabbitMQ at: {RABBIT_URL}")
    log(f"GenAI service endpoint: {GENAI_URL}")
    log(f"Listening on queue: {EMBED_QUEUE}")

    params = pika.URLParameters(RABBIT_URL)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()

    ch.queue_declare(queue=EMBED_QUEUE, durable=True)
    ch.basic_qos(prefetch_count=16)

    ch.basic_consume(queue=EMBED_QUEUE, on_message_callback=handle, auto_ack=False)
    log("Consumer started and ready to process messages")

    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        log("Received shutdown signal, stopping consumer...")
        ch.stop_consuming()
        conn.close()
        log("Consumer shutdown complete")

if __name__ == "__main__":
    log("Initializing Embedding Consumer")
    try:
        main()
    except Exception as e:
        log(f"Fatal error starting consumer: {str(e)}")
        sys.exit(1)