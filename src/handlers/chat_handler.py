import json
import logging
import os

from src.services.dynamo_service import DynamoService
from src.services.gemini_service import GeminiService
from src.services.sqs_service import SQSService

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SYSTEM_PROMPT = (
    "Sos un asistente de atención al cliente. Responde de forma clara, "
    "breve y profesional."
)

def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }

def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _response(400, {"error": "Body inválido, se esperaba JSON"})
    
    session_id = body.get("session_id")
    user_message = body.get("message")

    if not session_id or not user_message:
        return _response(400, {"error": "session_id y message son requeridos"})

    dynamo_service = DynamoService()
    llm_service = GeminiService() 
    sqs_service = SQSService()

    try:
        session = dynamo_service.append_message(session_id, "user", user_message)

        reply = llm_service.generate_reply(session["messages"], system_prompt=SYSTEM_PROMPT)

        dynamo_service.append_message(session_id, "assistant", reply)
    except RuntimeError as e:
        logger.error("Error procesando chat :%s", e)
        return _response(500, {"error": "Error interno procesando el mensaje"})

    try:
        sqs_service.publish_chat_event(session_id, user_message, reply)
    except RuntimeError as e:
        logger.warning("No se pudo publicar evento de analytics: %s", e)

    return _response(200, {"session_id": session_id, "reply": reply})
    