import argparse
import os
from dataclasses import replace
from datetime import date, time, timedelta
from uuid import uuid4

from dotenv import load_dotenv

from backend import (
    check_table_availability,
    create_booking,
    create_table,
    create_user,
    delete_booking,
    delete_table,
    delete_user,
    get_booking,
    update_booking,
)
from models.booking import Booking
from models.tables import Table
from models.user import User
from postgres_driver import PostgresDriver


def create_driver() -> PostgresDriver:
    load_dotenv()
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Не заданы переменные окружения: " + ", ".join(missing)
        )

    return PostgresDriver(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def expect_conflict(db: PostgresDriver, booking: Booking) -> None:
    try:
        create_booking(db, booking)
    except ValueError:
        print("[OK] Пересекающееся бронирование отклонено")
        return
    raise AssertionError("Пересекающееся бронирование не было отклонено")


def run_booking_scenarios(db: PostgresDriver) -> None:
    suffix = uuid4().hex
    user_id = None
    table_ids = []

    try:
        user_id = create_user(
            db,
            User(
                name="Booking Check",
                email=f"booking-check-{suffix}@example.com",
                password="temporary-check-password",
            ),
        )
        table_ids.append(
            create_table(db, Table(number=int(suffix[:7], 16), capacity=4))
        )
        table_ids.append(
            create_table(db, Table(number=int(suffix[7:14], 16), capacity=6))
        )
        booking_date = date.today() + timedelta(days=1)

        available = check_table_availability(
            db, table_ids[0], booking_date, time(18, 0), time(20, 0)
        )
        assert available, "Свободный стол определён как занятый"
        print("[OK] Свободный стол доступен")

        first = Booking(
            user_id=user_id,
            table_id=table_ids[0],
            booking_date=booking_date,
            start_time=time(18, 0),
            end_time=time(20, 0),
            guests_count=2,
        )
        first_id = create_booking(db, first)
        assert get_booking(db, first_id) is not None
        print("[OK] Бронирование создано и прочитано")

        expect_conflict(
            db,
            Booking(
                user_id=user_id,
                table_id=table_ids[0],
                booking_date=booking_date,
                start_time=time(19, 0),
                end_time=time(21, 0),
                guests_count=2,
            ),
        )

        adjacent = Booking(
            user_id=user_id,
            table_id=table_ids[0],
            booking_date=booking_date,
            start_time=time(20, 0),
            end_time=time(22, 0),
            guests_count=3,
        )
        adjacent_id = create_booking(db, adjacent)
        print("[OK] Бронирование сразу после предыдущего разрешено")

        other_table = Booking(
            user_id=user_id,
            table_id=table_ids[1],
            booking_date=booking_date,
            start_time=time(18, 0),
            end_time=time(20, 0),
            guests_count=4,
        )
        create_booking(db, other_table)
        print("[OK] Другой стол доступен в то же время")

        assert update_booking(db, first), "Не удалось обновить бронирование"
        print("[OK] Обновление без изменения времени не даёт ложный конфликт")

        try:
            update_booking(db, replace(adjacent, start_time=time(19, 0)))
        except ValueError:
            print("[OK] Конфликт при изменении времени отклонён")
        else:
            raise AssertionError("Конфликт при изменении времени не обнаружен")

        assert update_booking(db, replace(first, status="cancelled"))
        replacement_id = create_booking(
            db,
            Booking(
                user_id=user_id,
                table_id=table_ids[0],
                booking_date=booking_date,
                start_time=time(18, 0),
                end_time=time(20, 0),
                guests_count=2,
            ),
        )
        print("[OK] Отменённое бронирование освобождает стол")

        assert delete_booking(db, replacement_id)
        assert get_booking(db, replacement_id) is None
        assert get_booking(db, adjacent_id) is not None
        print("[OK] Бронирование удалено, остальные записи сохранены")
    finally:
        if user_id is not None:
            delete_user(db, user_id)
        for table_id in table_ids:
            delete_table(db, table_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Система бронирования столов")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Запустить проверку сценариев вместо графического интерфейса",
    )
    args = parser.parse_args()

    db = create_driver()
    try:
        db.create_tables()
        if args.check:
            run_booking_scenarios(db)
            print("Все сценарии бронирования пройдены; временные данные удалены.")
        else:
            import tkinter as tk

            from gui import BookingApp

            BookingApp(tk.Tk(), db).run()
    finally:
        db.close()


if __name__ == "__main__":
    main()
