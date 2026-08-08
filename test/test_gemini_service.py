import io
import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import pytest

from src.services.gemini_service import GeminiService


def _fake_response(payload):
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode("utf-8")
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def test_generate_reply_without_api_key_raises():
    service = GeminiService(api_key=None, model_id="gemini-flash-latest")

    with pytest.raises(RuntimeError):
        service.generate_reply([{"role": "user", "content": "hola"}])


@patch("src.services.gemini_service.urllib.request.urlopen")
def test_generate_reply_returns_text(mock_urlopen):
    mock_urlopen.return_value = _fake_response(
        {"candidates": [{"content": {"parts": [{"text": "hola, como estas"}]}}]}
    )
    service = GeminiService(api_key="fake-key", model_id="gemini-flash-latest")

    reply = service.generate_reply(
        [{"role": "user", "content": "hola"}], system_prompt="Sos un asistente"
    )

    assert reply == "hola, como estas"

    request = mock_urlopen.call_args[0][0]
    # La API key va por header, no como query param en la URL.
    headers = dict(request.header_items())
    assert headers.get("X-goog-api-key") == "fake-key"
    assert "key=" not in request.full_url


@patch("src.services.gemini_service.urllib.request.urlopen")
def test_generate_reply_wraps_http_error(mock_urlopen):
    mock_urlopen.side_effect = HTTPError(
        url="https://example.com",
        code=400,
        msg="Bad Request",
        hdrs=None,
        fp=io.BytesIO(b"detalle del error"),
    )
    service = GeminiService(api_key="fake-key")

    with pytest.raises(RuntimeError, match="400"):
        service.generate_reply([{"role": "user", "content": "hola"}])


@patch("src.services.gemini_service.urllib.request.urlopen")
def test_generate_reply_unexpected_response_shape_raises(mock_urlopen):
    mock_urlopen.return_value = _fake_response({"candidates": []})
    service = GeminiService(api_key="fake-key")

    with pytest.raises(RuntimeError):
        service.generate_reply([{"role": "user", "content": "hola"}])
