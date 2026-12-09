from typing import Literal

from pydantic import BaseModel

CommentPolicy = Literal["everyone", "friends", "friends_of_friends", "nobody"]
Speed = Literal["bullet", "blitz", "rapid", "classical"]
SPEED_NAMES = ["bullet", "blitz", "rapid", "classical"]


class PageSettings(BaseModel):
    page: int
    page_size: int


class PageInfo(BaseModel):
    page: int
    page_size: int
    total: int


class MessageResponse(BaseModel):
    message: str
