from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import Header, HTTPException
from .config import settings

_serializer = URLSafeTimedSerializer(settings.secret_key, salt="rag-workspace-v1")

def create_workspace_token() -> tuple[str, str]:
    import secrets
    workspace_id = secrets.token_urlsafe(18)
    return workspace_id, _serializer.dumps({"workspace_id": workspace_id})

def get_workspace_id(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="A workspace session is required.")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        data = _serializer.loads(token, max_age=60 * 60 * 24 * 30)
        workspace_id = data.get("workspace_id")
        if not workspace_id:
            raise BadSignature("Missing workspace")
        return workspace_id
    except SignatureExpired:
        raise HTTPException(status_code=401, detail="Your session expired. Start a new workspace.")
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid workspace session.")
