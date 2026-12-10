from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.models.common import PageInfo, Speed
from app.models.games import GameSummary

SearchType = Literal["games", "players", "users", "clubs", "notes"]
GameResult = Literal["1-0", "0-1", "1/2-1/2"]


class GameFilters(BaseModel):
    database_id: str | None
    result: GameResult | None
    eco_code: str | None
    opening_name: str | None
    speed: Speed | None
    min_rating: int | None
    max_rating: int | None
    played_from: date | None
    played_to: date | None


class SearchResultBase(BaseModel):
    highlights: dict[str, list[str]]


class GameSearchResult(GameSummary, SearchResultBase):
    pass


class PlayerSearchResult(SearchResultBase):
    username: str
    ratings: dict[str, int]
    games_count: int


class UserSearchResult(SearchResultBase):
    id: str
    username: str
    display_name: str


class ClubSearchResult(SearchResultBase):
    id: str
    name: str
    description: str


class NoteSearchResult(SearchResultBase):
    id: str
    game_id: str
    author_username: str
    text: str
    created_at: datetime


class FacetValue(BaseModel):
    value: str
    count: int


class GameFacets(BaseModel):
    database_id: list[FacetValue]
    result: list[FacetValue]
    speed: list[FacetValue]
    opening_name: list[FacetValue]


class SearchResponse(PageInfo):
    type: SearchType
    items: list[GameSearchResult] | list[PlayerSearchResult] | list[UserSearchResult] | list[ClubSearchResult] | list[NoteSearchResult]
    facets: GameFacets | None


class SuggestionResponse(BaseModel):
    items: list[str]
