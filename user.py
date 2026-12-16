from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class User:
    """Модель пользователя для будущей таблицы users."""

    name: str
    email: str
    password: str
    id: int | None = None
    phone: str | None = None
    role: str = "client"
    is_active: bool = True
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
