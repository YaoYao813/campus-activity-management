from datetime import datetime, timedelta, timezone

SHANGHAI_TZ = timezone(timedelta(hours=8))


def now() -> datetime:
    """北京时间 naive datetime，精确到秒。"""
    return datetime.now(SHANGHAI_TZ).replace(tzinfo=None, microsecond=0)


def fmt(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%d %H:%M:%S")
