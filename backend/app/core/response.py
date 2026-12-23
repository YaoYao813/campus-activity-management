from typing import Any


def success(data: Any = None) -> dict[str, Any]:
    return {"code": 0, "message": "success", "data": data}


def page_data(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    return {"items": items, "total": total, "page": page, "page_size": page_size}
