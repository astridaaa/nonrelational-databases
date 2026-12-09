from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.exceptions import RedisError

from app.services import account_service

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_by_token(token: str) -> dict | None:
    return account_service.find_user_by_session_token(token)


def get_current_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Login required")
    return credentials.credentials


def get_current_user(token: str = Depends(get_current_token)) -> dict:
    try:
        user = get_user_by_token(token)
    except RedisError:
        raise HTTPException(status_code=503, detail="Login is not available right now, please try again")
    if user is None:
        raise HTTPException(status_code=401, detail="Login required")
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict | None:
    if credentials is None:
        return None
    try:
        return get_user_by_token(credentials.credentials)
    except RedisError:
        return None
