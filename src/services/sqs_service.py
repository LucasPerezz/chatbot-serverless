import os
import json
import uuid
import boto3
from botocore.exceptions import ClientError

QUEUE_URL = os.environ.get("CHAT_EVENTS_QUEUE_URL")

class SQSService:
    def __init__(self, queue_url: str = QUEUE_URL):
        self.queue_url = queue_url
        self.sqs = boto3.client("sqs") 

    def publish_chat_event(self, session_id: str, user_message: str, bot_reply: str) -> str:
        if not self.queue_url:
            raise RuntimeError("CHAT_EVENTS_QUEUE_URL no está configurada")

        event_id = str(uuid.uuid4())
        message_body = {
            "event_id": event_id,  
            "session_id": session_id,
            "user_message": user_message,
            "bot_reply": bot_reply,
        }

        try:
            self.sqs.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(message_body),
                MessageAttributes={
                    "event_type": {"DataType": "String", "StringValue": "chat_message_processed"}
                },
            )
        except ClientError as e:
            raise RuntimeError(f"Error publicando evento SQS: {e}") from e

        return event_id