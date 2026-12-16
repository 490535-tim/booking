from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone


@dataclass
class Booking:
    """Модель бронирования стола для будущей таблицы bookings."""

    user_id: int
    table_id: int
    booking_date: date
    start_time: time
    end_time: time
    guests_count: int
    id: int | None = None
    status: str = "confirmed"
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
