from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.common import PageInfo, Speed

ClubVisibility = Literal["public", "private"]
ClubRole = Literal["owner", "moderator", "member"]
ChangeableClubRole = Literal["moderator", "member"]


class CreateClubRequest(BaseModel):
    name: str = Field(min_length=3, max_length=80)
    description: str = Field(default="", max_length=2000)
    visibility: ClubVisibility


class ClubBase(BaseModel):
    id: str
    name: str
    description: str
    visibility: ClubVisibility


class ClubSummary(ClubBase):
    member_count: int


class ClubListResponse(PageInfo):
    items: list[ClubSummary]


class ClubMember(BaseModel):
    user_id: str
    username: str
    role: ClubRole
    since: datetime


class ClubDetail(ClubBase):
    owner_id: str
    created_at: datetime
    members: list[ClubMember]


class JoinRequest(BaseModel):
    user_id: str
    username: str


class JoinRequestListResponse(BaseModel):
    items: list[JoinRequest]


class UpdateMemberRoleRequest(BaseModel):
    role: ChangeableClubRole


class ClubLeaderboardEntry(BaseModel):
    rank: int
    user_id: str
    username: str
    player_username: str
    rating: int


class ClubLeaderboardResponse(BaseModel):
    club_id: str
    speed: Speed
    items: list[ClubLeaderboardEntry]
