import json

import boto3
import pytest
from moto import mock_aws

from src.handlers import analytics_processor


@pytest.fixture
def analytics_table():
    with mock_aws():
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.create_table(
            TableName=analytics_processor.ANALYTICS_TABLE_NAME,
            AttributeDefinitions=[{"AttributeName": "event_id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "event_id", "KeyType": "HASH"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield boto3.resource("dynamodb", region_name="us-east-1").Table(
            analytics_processor.ANALYTICS_TABLE_NAME
        )


def _record(message_id, body):
    return {"messageId": message_id, "body": json.dumps(body)}


def test_lambda_handler_processes_new_event(analytics_table):
    event = {
        "Records": [
            _record(
                "m1",
                {
                    "event_id": "e1",
                    "session_id": "s1",
                    "user_message": "hola",
                    "bot_reply": "como estas",
                },
            )
        ]
    }

    result = analytics_processor.lambda_handler(event, None)

    assert result == {"batchItemFailures": []}
    item = analytics_table.get_item(Key={"event_id": "e1"})["Item"]
    assert item["session_id"] == "s1"
    assert item["user_message_length"] == 4
    assert item["bot_reply_length"] == 10


def test_lambda_handler_skips_already_processed_event(analytics_table):
    analytics_table.put_item(Item={"event_id": "e1", "session_id": "s1"})
    event = {
        "Records": [
            _record(
                "m1",
                {
                    "event_id": "e1",
                    "session_id": "s1",
                    "user_message": "hola",
                    "bot_reply": "como estas",
                },
            )
        ]
    }

    result = analytics_processor.lambda_handler(event, None)

    assert result == {"batchItemFailures": []}


def test_lambda_handler_reports_batch_item_failure_on_bad_payload(analytics_table):
    event = {"Records": [{"messageId": "m1", "body": "no-es-json"}]}

    result = analytics_processor.lambda_handler(event, None)

    assert result == {"batchItemFailures": [{"itemIdentifier": "m1"}]}
