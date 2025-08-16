import json
import os
import sys
import time
from datetime import datetime

import pika
import requests


RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://newsapp:newsapp_password@localhost:5672")
GENAI_URL = os.getenv("GENAI_BASE_URL", "http://localhost:9000")
EMBED_QUEUE = os.getenv("EMBED_QUEUE", "content.embed.upsert")


def ts():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def log(*args, **kwargs):
    print(f"[{ts()}]", *args, **kwargs)
    sys.stdout.flush()


def normalize_items(payload):
    """
    Accept either a single item or a list of items.
    Item shape: { type: "article"|"ad", id, text?, metadata? }
    """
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


def main():
    params = pika.URLParameters(RABBIT_URL)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()

    ch.queue_declare(queue=EMBED_QUEUE, durable=True)
    ch.basic_qos(prefetch_count=16)

    log(f"Listening on queue: {EMBED_QUEUE}")

    def handle(ch_, method, properties, body):
        recv_ts = ts()
        raw_preview = body[:300].decode("utf-8", errors="replace")
        routing_key = getattr(method, "routing_key", EMBED_QUEUE)
        delivery_tag = getattr(method, "delivery_tag", None)

        # Properties (optional, may be None)
        content_type = getattr(properties, "content_type", None) if properties else None
        message_id = getattr(properties, "message_id", None) if properties else None

        try:
            log(f"Event received: tag={delivery_tag} rk={routing_key} ct={content_type} msg_id={message_id}")
            log(f"Payload preview: {raw_preview}")

            payload = json.loads(body.decode("utf-8"))
            items = normalize_items(payload)
            log(f"Normalized items: count={len(items)}")

            if not items:
                log(f"Ack (empty/invalid) tag={delivery_tag}")
                ch_.basic_ack(delivery_tag=method.delivery_tag)
                return

            start = time.time()
            r = requests.post(f"{GENAI_URL}/embed", json={"items": items}, timeout=30)
            duration_ms = int((time.time() - start) * 1000)

            if 200 <= r.status_code < 300:
                log(f"/embed OK status={r.status_code} in {duration_ms}ms tag={delivery_tag}")
                ch_.basic_ack(delivery_tag=method.delivery_tag)
            else:
                log(f"/embed FAILED status={r.status_code} in {duration_ms}ms tag={delivery_tag} body={r.text[:200]}")
                ch_.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        except Exception as e:
            log(f"Exception while processing tag={delivery_tag}: {e}")
            ch_.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    ch.basic_consume(queue=EMBED_QUEUE, on_message_callback=handle, auto_ack=False)

    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        log("Stopping consumer...")
        ch.stop_consuming()
        conn.close()
        log("Connection closed.")


if __name__ == "__main__":
    main()
