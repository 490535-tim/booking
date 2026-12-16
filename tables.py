from dataclasses import dataclass


@dataclass
class Table:
    """Модель одного стола для будущей таблицы tables."""

    number: int
    capacity: int
    id: int | None = None
    location: str | None = None
    is_active: bool = True
