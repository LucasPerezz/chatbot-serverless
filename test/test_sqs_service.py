import json

import boto3
import pytest
from moto import mock_aws

from src.services.sqs_service import SQSService


@pytest.fixture
def sqs_queue():
    with mock_aws():
        client = boto3.client("sqs", region_name="us-east-1")
        queue_url = client.create_queue(QueueName="test-chat-events")["QueueUrl"]
        yield client, queue_url


def test_publish_chat_event_sends_message(sqs_queue):
    client, queue_url = sqs_queue
    service = SQSService(queue_url=queue_url)

    event_id = service.publish_chat_event("s1", "hola", "como estas?")

    messages = client.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=1)["Messages"]
    assert len(messages) == 1

    body = json.loads(messages[0]["Body"])
    assert body["event_id"] == event_id
    assert body["session_id"] == "s1"
    assert body["user_message"] == "hola"
    assert body["bot_reply"] == "como estas?"


def test_publish_chat_event_without_queue_url_raises():
    service = SQSService(queue_url=None)

    with pytest.raises(RuntimeError):
        service.publish_chat_event("s1", "hola", "chau")
