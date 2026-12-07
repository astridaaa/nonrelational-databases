from datetime import datetime

from pydantic import BaseModel

from app.models.common import PageInfo


class ShortUser(BaseModel):
    user_id: str
    username: str
    display_name: str


class Friend(ShortUser):
    since: datetime


class FriendListResponse(PageInfo):
    items: list[Friend]


class FriendRequestsResponse(BaseModel):
    incoming: list[ShortUser]
    outgoing: list[ShortUser]


class FriendSuggestion(BaseModel):
    user_id: str
    username: str
    mutual_friends: int


class FriendSuggestionsResponse(BaseModel):
    items: list[FriendSuggestion]


class MutualFriendsResponse(BaseModel):
    user_id: str
    count: int
    items: list[ShortUser]
