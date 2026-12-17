from pathlib import Path


def completed_from(deliveries: list[dict], min_price: int | float) -> list[dict]:
    """Вспомогательная фильтрация завершённых доставок с ценой >= min_price."""
    return [
        item for item in deliveries
        if item.get("status") == "done" and item.get("price", 0) >= min_price
    ]


# 05
def short_rows(deliveries: list[dict]) -> list[dict]:
    return [
        {"id": item["id"], "cargo": item["cargo"]}
        for item in deliveries
    ]


# 06
def top_deliveries(deliveries: list[dict], limit: int) -> list[dict]:
    if limit <= 0:
        return []
    sorted_items = sorted(
        deliveries,
        key=lambda item: item.get("price", 0),
        reverse=True,
    )
    return sorted_items[:limit]


# 07
def delivery_summary(deliveries: list[dict]) -> dict:
    done_items = [item for item in deliveries if item.get("status") == "done"]
    total = sum(item.get("price", 0) for item in done_items)
    return {
        "count": len(done_items),
        "total": total,
    }


