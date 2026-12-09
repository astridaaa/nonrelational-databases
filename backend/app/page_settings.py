from fastapi import Query

from app import settings
from app.models.common import PageSettings


def get_page_settings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
) -> PageSettings:
    return PageSettings(page=page, page_size=page_size)


def count_skipped_items(page_settings: PageSettings) -> int:
    return (page_settings.page - 1) * page_settings.page_size


def build_page(items: list, total: int, page_settings: PageSettings) -> dict:
    return {"page": page_settings.page, "page_size": page_settings.page_size, "total": total, "items": items}
