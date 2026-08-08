import json
import logging
import os
import time

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ANALYTICS_TABLE_NAME = os.environ.get("ANALYTICS_TABLE_NAME", "ChatAnalytics")

def _get_table():
    return boto3.resource("dynamodb").Table(ANALYTICS_TABLE_NAME)

def _is_already_processed(event_id: str) -> bool:
    try:
        response = _get_table().get_item(Key={"event_id": event_id})
    except ClientError as e:
        logger.error("Error chequeando idempotencia: %s", e)
        return False
    return "Item" in response

def lambda_handler(event, context):
    failures = []

    for record in event.get("Records", []):
        message_id = record["messageId"]
        try:
            payload = json.loads(record["body"])
            event_id = payload["event_id"]

            if _is_already_processed(event_id):
                logger.info("Evento %s ya procesado, se omite (idempotencia)", event_id)
                continue

            _get_table().put_item(
                Item={
                    "event_id": event_id,
                    "session_id": payload["session_id"],
                    "user_message_length": len(payload["user_message"]),
                    "bot_reply_length": len(payload["bot_reply"]),
                    "processed_at": int(time.time()),
                }
            )
            logger.info("Evento %s procesado correctamente", event_id)

        except Exception as e:  
            logger.error("Fallo procesando mensaje %s: %s", message_id, e)
            failures.append({"itemIdentifier": message_id})

    return {"batchItemFailures": failures}