import json
from decimal import Decimal
from unittest.mock import patch

from src.handlers import history_handler


def _event(session_id):
    return {"pathParameters": {"session_id": session_id}}


def test_lambda_handler_missing_session_id_returns_400():
    response = history_handler.lambda_handler({}, None)

    assert response["statusCode"] == 400


@patch("src.handlers.history_handler.DynamoService")
def test_lambda_handler_returns_messages(mock_dynamo_cls):
    mock_dynamo_cls.return_value.get_session.return_value = {
        "session_id": "s1",
        "messages": [
            {"role": "user", "content": "hola", "timestamp": Decimal("1700000000")},
            {"role": "assistant", "content": "buenas", "timestamp": Decimal("1700000001")},
        ],
    }

    response = history_handler.lambda_handler(_event("s1"), None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["session_id"] == "s1"
    assert [m["content"] for m in body["messages"]] == ["hola", "buenas"]
    # El Decimal de DynamoDB tiene que salir como número JSON, no romper el dumps.
    assert body["messages"][0]["timestamp"] == 1700000000


@patch("src.handlers.history_handler.DynamoService")
def test_lambda_handler_unknown_session_returns_empty_list(mock_dynamo_cls):
    mock_dynamo_cls.return_value.get_session.return_value = {
        "session_id": "nueva",
        "messages": [],
    }

    response = history_handler.lambda_handler(_event("nueva"), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["messages"] == []


@patch("src.handlers.history_handler.DynamoService")
def test_lambda_handler_dynamo_failure_returns_500(mock_dynamo_cls):
    mock_dynamo_cls.return_value.get_session.side_effect = RuntimeError("boom")

    response = history_handler.lambda_handler(_event("s1"), None)

    assert response["statusCode"] == 500
