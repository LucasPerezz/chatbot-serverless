import json
from unittest.mock import patch

from src.handlers import chat_handler


def _event(body):
    return {"body": json.dumps(body)}


def test_lambda_handler_invalid_json_returns_400():
    response = chat_handler.lambda_handler({"body": "no-es-json"}, None)

    assert response["statusCode"] == 400


def test_lambda_handler_missing_fields_returns_400():
    response = chat_handler.lambda_handler(_event({"session_id": "s1"}), None)

    assert response["statusCode"] == 400


@patch("src.handlers.chat_handler.SQSService")
@patch("src.handlers.chat_handler.GeminiService")
@patch("src.handlers.chat_handler.DynamoService")
def test_lambda_handler_happy_path(mock_dynamo_cls, mock_gemini_cls, mock_sqs_cls):
    mock_dynamo_cls.return_value.append_message.return_value = {
        "messages": [{"role": "user", "content": "hola"}]
    }
    mock_gemini_cls.return_value.generate_reply.return_value = "como puedo ayudarte?"

    response = chat_handler.lambda_handler(
        _event({"session_id": "s1", "message": "hola"}), None
    )

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {
        "session_id": "s1",
        "reply": "como puedo ayudarte?",
    }
    assert mock_dynamo_cls.return_value.append_message.call_count == 2
    mock_sqs_cls.return_value.publish_chat_event.assert_called_once_with(
        "s1", "hola", "como puedo ayudarte?"
    )


@patch("src.handlers.chat_handler.SQSService")
@patch("src.handlers.chat_handler.GeminiService")
@patch("src.handlers.chat_handler.DynamoService")
def test_lambda_handler_llm_failure_returns_500(mock_dynamo_cls, mock_gemini_cls, mock_sqs_cls):
    mock_dynamo_cls.return_value.append_message.return_value = {"messages": []}
    mock_gemini_cls.return_value.generate_reply.side_effect = RuntimeError("boom")

    response = chat_handler.lambda_handler(
        _event({"session_id": "s1", "message": "hola"}), None
    )

    assert response["statusCode"] == 500


@patch("src.handlers.chat_handler.SQSService")
@patch("src.handlers.chat_handler.GeminiService")
@patch("src.handlers.chat_handler.DynamoService")
def test_lambda_handler_sqs_failure_does_not_break_response(
    mock_dynamo_cls, mock_gemini_cls, mock_sqs_cls
):
    mock_dynamo_cls.return_value.append_message.return_value = {"messages": []}
    mock_gemini_cls.return_value.generate_reply.return_value = "ok"
    mock_sqs_cls.return_value.publish_chat_event.side_effect = RuntimeError("cola caida")

    response = chat_handler.lambda_handler(
        _event({"session_id": "s1", "message": "hola"}), None
    )

    assert response["statusCode"] == 200
