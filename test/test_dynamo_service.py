import boto3
import pytest
from moto import mock_aws

from src.services.dynamo_service import DynamoService

TABLE_NAME = "TestChatSessions"


@pytest.fixture
def dynamo_service():
    with mock_aws():
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.create_table(
            TableName=TABLE_NAME,
            AttributeDefinitions=[{"AttributeName": "session_id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "session_id", "KeyType": "HASH"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield DynamoService(table_name=TABLE_NAME)


def test_get_session_returns_empty_when_missing(dynamo_service):
    session = dynamo_service.get_session("does-not-exist")

    assert session == {"session_id": "does-not-exist", "messages": []}


def test_append_message_creates_and_returns_session(dynamo_service):
    session = dynamo_service.append_message("s1", "user", "hola")

    assert session["session_id"] == "s1"
    assert len(session["messages"]) == 1
    assert session["messages"][0]["role"] == "user"
    assert session["messages"][0]["content"] == "hola"


def test_append_message_accumulates_history(dynamo_service):
    dynamo_service.append_message("s2", "user", "uno")
    session = dynamo_service.append_message("s2", "assistant", "dos")

    assert [m["content"] for m in session["messages"]] == ["uno", "dos"]

    fetched = dynamo_service.get_session("s2")
    assert [m["content"] for m in fetched["messages"]] == ["uno", "dos"]


def test_append_message_trims_and_persists_history(dynamo_service):
    session = None
    for i in range(25):
        session = dynamo_service.append_message("s3", "user", f"msg-{i}")

    assert len(session["messages"]) == 20
    assert session["messages"][0]["content"] == "msg-5"
    assert session["messages"][-1]["content"] == "msg-24"

    # El recorte se debe persistir en DynamoDB, no solo devolverse en memoria.
    fetched = dynamo_service.get_session("s3")
    assert len(fetched["messages"]) == 20
