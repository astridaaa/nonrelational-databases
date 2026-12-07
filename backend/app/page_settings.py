from fastapi import Query

from app import settings
from app.models.common import PageSettings


def get_page_settings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
) -> PageSettings:
    return PageSettings(page=page, page_size=page_size)
