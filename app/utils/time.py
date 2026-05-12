from datetime import UTC, datetime, time


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_day_bounds() -> tuple[datetime, datetime]:
    now = utc_now()
    start = datetime.combine(now.date(), time.min, tzinfo=UTC)
    end = datetime.combine(now.date(), time.max, tzinfo=UTC)
    return start, end

