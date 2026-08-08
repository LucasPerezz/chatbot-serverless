import os
import json
import urllib.request
import urllib.error

API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL_ID = os.environ.get("GEMINI_MODEL_ID", "gemini-flash-latest")
MAX_OUTPUT_TOKENS = 1000

class GeminiService:
    def __init__(self, api_key: str = API_KEY, model_id: str = MODEL_ID):
        self.api_key = api_key
        self.model_id = model_id

    def generate_reply(self, messages: list[dict], system_prompt: str = "") -> str:
        if not self.api_key:
            raise RuntimeError("Falta la variable de entorno GEMINI_API_KEY")

        contents = [
            {
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": [{"text": m["content"]}],
            }
            for m in messages
            if m["role"] in ("user", "assistant")
        ]

        body = {"contents": contents, "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS}}
        if system_prompt:
            body["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_id}:generateContent"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                result = json.loads(response.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Error invocando Gemini ({e.code}): {detail}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Error invocando Gemini: {e.reason}") from e

        try:
            return result["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            raise RuntimeError(f"Respuesta inesperada de Gemini: {result}") from e