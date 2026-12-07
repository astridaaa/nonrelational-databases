from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services import sample_data

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_by_token(token: str) -> dict | None:
    return sample_data.build_sample_user()


def get_current_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Login required")
    return credentials.credentials


def get_current_user(token: str = Depends(get_current_token)) -> dict:
    user = get_user_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Login required")
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict | None:
    if credentials is None:
        return None
    return get_user_by_token(credentials.credentials)
