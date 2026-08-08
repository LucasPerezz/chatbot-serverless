import os
import time
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("SESSIONS_TABLE_NAME", "ChatSessions")
DYNAMODB_ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT_URL")
MAX_HISTORY_MESSAGES = 20

class DynamoService:
    def __init__(self, table_name: str = TABLE_NAME):
        self.table = boto3.resource("dynamodb", endpoint_url=DYNAMODB_ENDPOINT_URL).Table(table_name)

    def get_session(self, session_id: str) -> dict:
        try:
            response = self.table.get_item(Key={"session_id": session_id})
        except ClientError as e:
            raise RuntimeError(f"Error leyendo sesión {session_id}: {e}") from e

        item = response.get("Item")
        if not item:
            return {"session_id": session_id, "messages": []}
        return item

    def append_message(self, session_id: str, role: str, content: str) -> dict:
        new_message = {"role": role, "content": content, "timestamp": int(time.time())}

        try:
            response = self.table.update_item(
                Key={"session_id": session_id},
                UpdateExpression=(
                    "SET messages = list_append(if_not_exists(messages, :empty), :msg), "
                    "updated_at = :now"
                ),
                ExpressionAttributeValues={
                    ":msg": [new_message],
                    ":empty": [],
                    ":now": int(time.time()),
                },
                ReturnValues="ALL_NEW",
            )
        except ClientError as e:
            raise RuntimeError(f"Error escribiendo en sesión {session_id}: {e}") from e

        item = response["Attributes"]
        messages = item.get("messages", [])

        if len(messages) > MAX_HISTORY_MESSAGES:
            messages = messages[-MAX_HISTORY_MESSAGES:]
            try:
                self.table.update_item(
                    Key={"session_id": session_id},
                    UpdateExpression="SET messages = :msgs",
                    ExpressionAttributeValues={":msgs": messages},
                )
            except ClientError as e:
                raise RuntimeError(f"Error recortando historial de sesión {session_id}: {e}") from e
            item["messages"] = messages

        return item