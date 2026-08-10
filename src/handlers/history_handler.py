import json
import logging
from decimal import Decimal

from src.services.dynamo_service import DynamoService

logger = logging.getLogger()
logger.setLevel(logging.INFO)

    # DynamoDB devuelve los números como Decimal y json.dumps no los sabe serializar.
def _json_default(value):
    if isinstance(value, Decimal):
        return int(value)
    raise TypeError(f"Tipo no serializable: {type(value).__name__}")

def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=_json_default),
    }

def lambda_handler(event, context):
    session_id = (event.get("pathParameters") or {}).get("session_id")

    if not session_id:
        return _response(400, {"error": "session_id es requerido"})

    try:
        session = DynamoService().get_session(session_id)
    except RuntimeError as e:
        logger.error("Error leyendo historial de %s: %s", session_id, e)
        return _response(500, {"error": "Error interno leyendo el historial"})

    return _response(200, {
        "session_id": session_id,
        "messages": session.get("messages", []),
    })
