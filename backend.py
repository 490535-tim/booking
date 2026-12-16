from datetime import date, time

from models.booking import Booking
from models.tables import Table
from models.user import User
from postgres_driver import PostgresDriver


def create_user(db: PostgresDriver, user: User) -> int:
    return db.add_user(user)


def get_users(db: PostgresDriver) -> list[User]:
    return db.get_all_users()


def get_user(db: PostgresDriver, user_id: int) -> User | None:
    return db.get_user(user_id)


def update_user(db: PostgresDriver, user: User) -> bool:
    return db.update_user(user)


def delete_user(db: PostgresDriver, user_id: int) -> bool:
    return db.delete_user(user_id)


def create_table(db: PostgresDriver, table: Table) -> int:
    return db.add_table(table)


def get_tables(db: PostgresDriver) -> list[Table]:
    return db.get_all_tables()


def get_table(db: PostgresDriver, table_id: int) -> Table | None:
    return db.get_table(table_id)


def update_table(db: PostgresDriver, table: Table) -> bool:
    return db.update_table(table)


def delete_table(db: PostgresDriver, table_id: int) -> bool:
    return db.delete_table(table_id)


def check_table_availability(
    db: PostgresDriver,
    table_id: int,
    booking_date: date,
    start_time: time,
    end_time: time,
    exclude_booking_id: int | None = None,
) -> bool:
    return db.check_table_availability(
        table_id=table_id,
        booking_date=booking_date,
        start_time=start_time,
        end_time=end_time,
        exclude_booking_id=exclude_booking_id,
    )


def create_booking(db: PostgresDriver, booking: Booking) -> int:
    if booking.status != "cancelled" and not check_table_availability(
        db=db,
        table_id=booking.table_id,
        booking_date=booking.booking_date,
        start_time=booking.start_time,
        end_time=booking.end_time,
    ):
        raise ValueError("Стол уже забронирован на выбранное время")
    return db.add_booking(booking)


def get_bookings(db: PostgresDriver) -> list[Booking]:
    return db.get_all_bookings()


def get_booking(db: PostgresDriver, booking_id: int) -> Booking | None:
    return db.get_booking(booking_id)


def update_booking(db: PostgresDriver, booking: Booking) -> bool:
    if booking.status != "cancelled" and not check_table_availability(
        db=db,
        table_id=booking.table_id,
        booking_date=booking.booking_date,
        start_time=booking.start_time,
        end_time=booking.end_time,
        exclude_booking_id=booking.id,
    ):
        raise ValueError("Стол уже забронирован на выбранное время")
    return db.update_booking(booking)


def delete_booking(db: PostgresDriver, booking_id: int) -> bool:
    return db.delete_booking(booking_id)
