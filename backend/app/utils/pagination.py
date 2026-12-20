
from math import ceil


def paginate(
    items: list,
    total: int,
    page: int = 1,
    page_size: int = 50
):
    total_pages = ceil(total / page_size) if page_size else 0

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_previous": page > 1,
        "data": items
    }
