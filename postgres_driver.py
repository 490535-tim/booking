from datetime import date, time

import psycopg2
from psycopg2 import Error

from models.booking import Booking
from models.tables import Table
from models.user import User


class PostgresDriver:
    def __init__(self, host, port, dbname, user, password):
        try:
            self.conn = psycopg2.connect(
                host=host,
                port=port,
                dbname=dbname,
                user=user,
                password=password
            )
        except Error as e:
            print(f"Ошибка подключения к БД: {e}")
            raise

    def create_tables(self):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS users (
                            id         SERIAL PRIMARY KEY,
                            name       TEXT NOT NULL,
                            email      TEXT NOT NULL UNIQUE,
                            password   TEXT NOT NULL,
                            phone      TEXT,
                            role       TEXT NOT NULL DEFAULT 'client',
                            is_active  BOOLEAN NOT NULL DEFAULT TRUE,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                    """)
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS tables (
                            id        SERIAL PRIMARY KEY,
                            number    INT NOT NULL UNIQUE,
                            capacity  INT NOT NULL,
                            location  TEXT,
                            is_active BOOLEAN NOT NULL DEFAULT TRUE
                        );
                    """)
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS bookings (
                            id           SERIAL PRIMARY KEY,
                            user_id      INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            table_id     INT NOT NULL REFERENCES tables(id) ON DELETE CASCADE,
                            booking_date DATE NOT NULL,
                            start_time   TIME NOT NULL,
                            end_time     TIME NOT NULL,
                            guests_count INT NOT NULL,
                            status       TEXT NOT NULL DEFAULT 'confirmed',
                            created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                    """)
        except Error as e:
            print(f"Ошибка создания таблиц: {e}")
            raise

    def add_user(self, user: User):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO users (
                            name, email, password, phone, role, is_active, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            user.name,
                            user.email,
                            user.password,
                            user.phone,
                            user.role,
                            user.is_active,
                            user.created_at,
                        ),
                    )
                    user.id = cur.fetchone()[0]
                    return user.id
        except Error as e:
            print(f"Ошибка добавления пользователя: {e}")
            raise

    def add_table(self, table: Table):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO tables (number, capacity, location, is_active)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id
                        """,
                        (table.number, table.capacity, table.location, table.is_active),
                    )
                    table.id = cur.fetchone()[0]
                    return table.id
        except Error as e:
            print(f"Ошибка добавления стола: {e}")
            raise

    def add_booking(self, booking: Booking):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO bookings (
                            user_id, table_id, booking_date, start_time,
                            end_time, guests_count, status, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            booking.user_id,
                            booking.table_id,
                            booking.booking_date,
                            booking.start_time,
                            booking.end_time,
                            booking.guests_count,
                            booking.status,
                            booking.created_at,
                        ),
                    )
                    booking.id = cur.fetchone()[0]
                    return booking.id
        except Error as e:
            print(f"Ошибка добавления бронирования: {e}")
            raise

    def get_all_users(self) -> list[User]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT id, name, email, password, phone, role, is_active, created_at
                    FROM users
                    ORDER BY id;
                """)
                return [
                    User(
                        id=row[0],
                        name=row[1],
                        email=row[2],
                        password=row[3],
                        phone=row[4],
                        role=row[5],
                        is_active=row[6],
                        created_at=row[7],
                    )
                    for row in cur.fetchall()
                ]
        except Error as e:
            print(f"Ошибка получения пользователей: {e}")
            raise

    def get_all_tables(self) -> list[Table]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT id, number, capacity, location, is_active
                    FROM tables
                    ORDER BY id;
                """)
                return [
                    Table(
                        id=row[0],
                        number=row[1],
                        capacity=row[2],
                        location=row[3],
                        is_active=row[4],
                    )
                    for row in cur.fetchall()
                ]
        except Error as e:
            print(f"Ошибка получения столов: {e}")
            raise

    def get_all_bookings(self) -> list[Booking]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT id, user_id, table_id, booking_date, start_time,
                           end_time, guests_count, status, created_at
                    FROM bookings
                    ORDER BY id;
                """)
                return [
                    Booking(
                        id=row[0],
                        user_id=row[1],
                        table_id=row[2],
                        booking_date=row[3],
                        start_time=row[4],
                        end_time=row[5],
                        guests_count=row[6],
                        status=row[7],
                        created_at=row[8],
                    )
                    for row in cur.fetchall()
                ]
        except Error as e:
            print(f"Ошибка получения бронирований: {e}")
            raise

    def get_user(self, user_id: int) -> User | None:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, name, email, password, phone, role, is_active, created_at
                    FROM users
                    WHERE id = %s
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                return User(
                    id=row[0],
                    name=row[1],
                    email=row[2],
                    password=row[3],
                    phone=row[4],
                    role=row[5],
                    is_active=row[6],
                    created_at=row[7],
                )
        except Error as e:
            print(f"Ошибка получения пользователя: {e}")
            raise

    def get_table(self, table_id: int) -> Table | None:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, number, capacity, location, is_active
                    FROM tables
                    WHERE id = %s
                    """,
                    (table_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                return Table(
                    id=row[0],
                    number=row[1],
                    capacity=row[2],
                    location=row[3],
                    is_active=row[4],
                )
        except Error as e:
            print(f"Ошибка получения стола: {e}")
            raise

    def get_booking(self, booking_id: int) -> Booking | None:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, user_id, table_id, booking_date, start_time,
                           end_time, guests_count, status, created_at
                    FROM bookings
                    WHERE id = %s
                    """,
                    (booking_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                return Booking(
                    id=row[0],
                    user_id=row[1],
                    table_id=row[2],
                    booking_date=row[3],
                    start_time=row[4],
                    end_time=row[5],
                    guests_count=row[6],
                    status=row[7],
                    created_at=row[8],
                )
        except Error as e:
            print(f"Ошибка получения бронирования: {e}")
            raise

    def check_table_availability(
        self,
        table_id: int,
        booking_date: date,
        start_time: time,
        end_time: time,
        exclude_booking_id: int | None = None,
    ) -> bool:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT NOT EXISTS (
                        SELECT 1
                        FROM bookings
                        WHERE table_id = %s
                          AND booking_date = %s
                          AND status <> 'cancelled'
                          AND start_time < %s
                          AND end_time > %s
                          AND (%s::INT IS NULL OR id <> %s)
                    )
                    """,
                    (
                        table_id,
                        booking_date,
                        end_time,
                        start_time,
                        exclude_booking_id,
                        exclude_booking_id,
                    ),
                )
                return cur.fetchone()[0]
        except Error as e:
            print(f"Ошибка проверки доступности стола: {e}")
            raise

    def update_user(self, user: User) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE users
                        SET name = %s, email = %s, password = %s, phone = %s,
                            role = %s, is_active = %s
                        WHERE id = %s
                        """,
                        (
                            user.name,
                            user.email,
                            user.password,
                            user.phone,
                            user.role,
                            user.is_active,
                            user.id,
                        ),
                    )
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка обновления пользователя: {e}")
            raise

    def delete_user(self, user_id: int) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка удаления пользователя: {e}")
            raise

    def update_table(self, table: Table) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE tables
                        SET number = %s, capacity = %s, location = %s,
                            is_active = %s
                        WHERE id = %s
                        """,
                        (
                            table.number,
                            table.capacity,
                            table.location,
                            table.is_active,
                            table.id,
                        ),
                    )
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка обновления стола: {e}")
            raise

    def delete_table(self, table_id: int) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute("DELETE FROM tables WHERE id = %s", (table_id,))
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка удаления стола: {e}")
            raise

    def update_booking(self, booking: Booking) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE bookings
                        SET user_id = %s, table_id = %s, booking_date = %s,
                            start_time = %s, end_time = %s, guests_count = %s,
                            status = %s
                        WHERE id = %s
                        """,
                        (
                            booking.user_id,
                            booking.table_id,
                            booking.booking_date,
                            booking.start_time,
                            booking.end_time,
                            booking.guests_count,
                            booking.status,
                            booking.id,
                        ),
                    )
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка обновления бронирования: {e}")
            raise

    def delete_booking(self, booking_id: int) -> bool:
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute(
                        "DELETE FROM bookings WHERE id = %s",
                        (booking_id,),
                    )
                    return cur.rowcount > 0
        except Error as e:
            print(f"Ошибка удаления бронирования: {e}")
            raise

    def close(self):
        if self.conn:
            self.conn.close()