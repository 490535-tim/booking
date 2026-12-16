import tkinter as tk
from datetime import date, time, timedelta
from tkinter import messagebox, ttk

from backend import (
    check_table_availability,
    create_booking,
    create_table,
    create_user,
    delete_booking,
    delete_table,
    delete_user,
    get_bookings,
    get_tables,
    get_users,
    update_booking,
    update_table,
    update_user,
)
from models.booking import Booking
from models.tables import Table
from models.user import User
from postgres_driver import PostgresDriver


class BookingApp:
    def __init__(self, root: tk.Tk, db: PostgresDriver):
        self.root = root
        self.db = db
        self.root.title("Бронирование столов")
        self.root.geometry("1200x720")
        self.root.minsize(1000, 650)

        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(
            self.root,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=5,
        ).pack(side="bottom", fill="x")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self._build_users_tab()
        self._build_tables_tab()
        self._build_bookings_tab()
        self.refresh_all()

    def run(self) -> None:
        self.root.mainloop()

    def _call(self, callback, *args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except Exception as exc:
            self.status_var.set("Ошибка выполнения операции")
            messagebox.showerror("Ошибка", str(exc), parent=self.root)
            return None

    @staticmethod
    def _required(value: str, field_name: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"Заполните поле «{field_name}»")
        return value

    @staticmethod
    def _positive_int(value: str, field_name: str) -> int:
        try:
            number = int(value)
        except ValueError as exc:
            raise ValueError(f"Поле «{field_name}» должно содержать целое число") from exc
        if number <= 0:
            raise ValueError(f"Поле «{field_name}» должно быть больше нуля")
        return number

    @staticmethod
    def _form_id(variable: tk.StringVar, entity_name: str) -> int:
        value = variable.get().strip()
        if not value:
            raise ValueError(f"Сначала выберите {entity_name} в таблице")
        return int(value)

    @staticmethod
    def _format_datetime(value) -> str:
        return value.strftime("%Y-%m-%d %H:%M") if value else ""

    @staticmethod
    def _fill_tree(tree: ttk.Treeview, rows) -> None:
        children = tree.get_children()
        if children:
            tree.delete(*children)
        for row in rows:
            tree.insert("", "end", values=row)

    @staticmethod
    def _clear_selection(tree: ttk.Treeview) -> None:
        selected = tree.selection()
        if selected:
            tree.selection_remove(selected)

    def _make_buttons(self, parent, buttons) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="x", padx=10, pady=5)
        for text, command in buttons:
            ttk.Button(frame, text=text, command=command).pack(
                side="left", padx=(0, 6)
            )

    def _make_tree(self, parent, columns) -> ttk.Treeview:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        tree = ttk.Treeview(
            frame,
            columns=[column[0] for column in columns],
            show="headings",
            selectmode="browse",
        )
        vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)

        for name, title, width in columns:
            tree.heading(name, text=title)
            tree.column(name, width=width, minwidth=50, anchor="w")

        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        return tree

    def _build_users_tab(self) -> None:
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Пользователи")

        self.user_id_var = tk.StringVar()
        self.user_name_var = tk.StringVar()
        self.user_email_var = tk.StringVar()
        self.user_password_var = tk.StringVar()
        self.user_phone_var = tk.StringVar()
        self.user_role_var = tk.StringVar(value="client")
        self.user_active_var = tk.BooleanVar(value=True)

        form = ttk.LabelFrame(tab, text="Данные пользователя", padding=10)
        form.pack(fill="x", padx=10, pady=(10, 5))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(form, text="Имя:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.user_name_var).grid(
            row=0, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Email:").grid(row=0, column=2, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.user_email_var).grid(
            row=0, column=3, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Пароль:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.user_password_var, show="*").grid(
            row=1, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Телефон:").grid(row=1, column=2, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.user_phone_var).grid(
            row=1, column=3, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Роль:").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        ttk.Combobox(
            form,
            textvariable=self.user_role_var,
            values=("client", "admin"),
            state="readonly",
        ).grid(row=2, column=1, sticky="ew", padx=5, pady=4)
        ttk.Checkbutton(form, text="Активен", variable=self.user_active_var).grid(
            row=2, column=2, sticky="w", padx=5, pady=4
        )
        ttk.Label(form, text="ID:").grid(row=2, column=3, sticky="e", padx=5, pady=4)
        ttk.Label(form, textvariable=self.user_id_var).grid(
            row=3, column=3, sticky="e", padx=5, pady=4
        )

        self._make_buttons(
            tab,
            (
                ("Добавить", self.add_user),
                ("Сохранить изменения", self.save_user),
                ("Удалить", self.remove_user),
                ("Очистить форму", self.clear_user_form),
                ("Обновить список", self.refresh_all),
            ),
        )
        self.users_tree = self._make_tree(
            tab,
            (
                ("id", "ID", 55),
                ("name", "Имя", 150),
                ("email", "Email", 220),
                ("phone", "Телефон", 130),
                ("role", "Роль", 80),
                ("active", "Активен", 75),
                ("created", "Создан", 140),
            ),
        )
        self.users_tree.bind("<<TreeviewSelect>>", self._load_selected_user)

    def _build_tables_tab(self) -> None:
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Столы")

        self.table_id_var = tk.StringVar()
        self.table_number_var = tk.StringVar()
        self.table_capacity_var = tk.StringVar(value="2")
        self.table_location_var = tk.StringVar()
        self.table_active_var = tk.BooleanVar(value=True)

        form = ttk.LabelFrame(tab, text="Данные стола", padding=10)
        form.pack(fill="x", padx=10, pady=(10, 5))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(form, text="Номер:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.table_number_var).grid(
            row=0, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Вместимость:").grid(row=0, column=2, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.table_capacity_var).grid(
            row=0, column=3, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Расположение:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.table_location_var).grid(
            row=1, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Checkbutton(form, text="Активен", variable=self.table_active_var).grid(
            row=1, column=2, sticky="w", padx=5, pady=4
        )
        ttk.Label(form, text="ID:").grid(row=1, column=3, sticky="e", padx=5, pady=4)
        ttk.Label(form, textvariable=self.table_id_var).grid(
            row=2, column=3, sticky="e", padx=5, pady=4
        )

        self._make_buttons(
            tab,
            (
                ("Добавить", self.add_table),
                ("Сохранить изменения", self.save_table),
                ("Удалить", self.remove_table),
                ("Очистить форму", self.clear_table_form),
                ("Обновить список", self.refresh_all),
            ),
        )
        self.tables_tree = self._make_tree(
            tab,
            (
                ("id", "ID", 55),
                ("number", "Номер", 90),
                ("capacity", "Вместимость", 110),
                ("location", "Расположение", 250),
                ("active", "Активен", 90),
            ),
        )
        self.tables_tree.bind("<<TreeviewSelect>>", self._load_selected_table)

    def _build_bookings_tab(self) -> None:
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Бронирования")

        self.booking_id_var = tk.StringVar()
        self.booking_user_var = tk.StringVar()
        self.booking_table_var = tk.StringVar()
        self.booking_date_var = tk.StringVar(
            value=(date.today() + timedelta(days=1)).isoformat()
        )
        self.booking_start_var = tk.StringVar(value="18:00")
        self.booking_end_var = tk.StringVar(value="20:00")
        self.booking_guests_var = tk.StringVar(value="2")
        self.booking_status_var = tk.StringVar(value="confirmed")

        form = ttk.LabelFrame(tab, text="Данные бронирования", padding=10)
        form.pack(fill="x", padx=10, pady=(10, 5))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(form, text="Пользователь:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.booking_user_combo = ttk.Combobox(
            form, textvariable=self.booking_user_var, state="readonly"
        )
        self.booking_user_combo.grid(row=0, column=1, columnspan=3, sticky="ew", padx=5, pady=4)
        ttk.Label(form, text="Стол:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        self.booking_table_combo = ttk.Combobox(
            form, textvariable=self.booking_table_var, state="readonly"
        )
        self.booking_table_combo.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5, pady=4)

        ttk.Label(form, text="Дата (ГГГГ-ММ-ДД):").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.booking_date_var).grid(
            row=2, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Гостей:").grid(row=2, column=2, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.booking_guests_var).grid(
            row=2, column=3, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Начало (ЧЧ:ММ):").grid(row=3, column=0, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.booking_start_var).grid(
            row=3, column=1, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Окончание (ЧЧ:ММ):").grid(row=3, column=2, sticky="w", padx=5, pady=4)
        ttk.Entry(form, textvariable=self.booking_end_var).grid(
            row=3, column=3, sticky="ew", padx=5, pady=4
        )
        ttk.Label(form, text="Статус:").grid(row=4, column=0, sticky="w", padx=5, pady=4)
        ttk.Combobox(
            form,
            textvariable=self.booking_status_var,
            values=("confirmed", "cancelled"),
            state="readonly",
        ).grid(row=4, column=1, sticky="ew", padx=5, pady=4)
        ttk.Label(form, text="ID:").grid(row=4, column=2, sticky="e", padx=5, pady=4)
        ttk.Label(form, textvariable=self.booking_id_var).grid(
            row=4, column=3, sticky="w", padx=5, pady=4
        )

        self._make_buttons(
            tab,
            (
                ("Проверить доступность", self.check_availability),
                ("Добавить", self.add_booking),
                ("Сохранить изменения", self.save_booking),
                ("Удалить", self.remove_booking),
                ("Очистить форму", self.clear_booking_form),
                ("Обновить список", self.refresh_all),
            ),
        )
        self.bookings_tree = self._make_tree(
            tab,
            (
                ("id", "ID", 50),
                ("user", "Пользователь", 180),
                ("table", "Стол", 90),
                ("date", "Дата", 100),
                ("start", "Начало", 75),
                ("end", "Окончание", 85),
                ("guests", "Гостей", 65),
                ("status", "Статус", 90),
                ("created", "Создано", 140),
            ),
        )
        self.bookings_tree.bind("<<TreeviewSelect>>", self._load_selected_booking)

    def refresh_all(self) -> None:
        users = self._call(get_users, self.db)
        tables = self._call(get_tables, self.db)
        bookings = self._call(get_bookings, self.db)
        if users is None or tables is None or bookings is None:
            return

        self.users_by_id = {user.id: user for user in users}
        self.tables_by_id = {table.id: table for table in tables}
        self.bookings_by_id = {booking.id: booking for booking in bookings}

        self._fill_tree(
            self.users_tree,
            (
                (
                    user.id,
                    user.name,
                    user.email,
                    user.phone or "",
                    user.role,
                    "Да" if user.is_active else "Нет",
                    self._format_datetime(user.created_at),
                )
                for user in users
            ),
        )
        self._fill_tree(
            self.tables_tree,
            (
                (
                    table.id,
                    table.number,
                    table.capacity,
                    table.location or "",
                    "Да" if table.is_active else "Нет",
                )
                for table in tables
            ),
        )
        self._fill_tree(
            self.bookings_tree,
            (
                (
                    booking.id,
                    self.users_by_id[booking.user_id].name,
                    self.tables_by_id[booking.table_id].number,
                    booking.booking_date.isoformat(),
                    booking.start_time.strftime("%H:%M"),
                    booking.end_time.strftime("%H:%M"),
                    booking.guests_count,
                    booking.status,
                    self._format_datetime(booking.created_at),
                )
                for booking in bookings
            ),
        )
        self._refresh_booking_choices()
        self.status_var.set("Данные обновлены")

    def _refresh_booking_choices(self) -> None:
        self.booking_user_labels = {
            user.id: f"{user.id} — {user.name} ({user.email})"
            for user in self.users_by_id.values()
        }
        self.booking_user_ids = {
            label: user_id for user_id, label in self.booking_user_labels.items()
        }
        self.booking_table_labels = {
            table.id: f"{table.id} — стол {table.number}, {table.capacity} мест"
            for table in self.tables_by_id.values()
        }
        self.booking_table_ids = {
            label: table_id for table_id, label in self.booking_table_labels.items()
        }
        self.booking_user_combo.configure(values=list(self.booking_user_ids))
        self.booking_table_combo.configure(values=list(self.booking_table_ids))

    def _read_user_form(self, with_id: bool = False) -> User:
        return User(
            id=self._form_id(self.user_id_var, "пользователя") if with_id else None,
            name=self._required(self.user_name_var.get(), "Имя"),
            email=self._required(self.user_email_var.get(), "Email"),
            password=self._required(self.user_password_var.get(), "Пароль"),
            phone=self.user_phone_var.get().strip() or None,
            role=self.user_role_var.get(),
            is_active=self.user_active_var.get(),
        )

    def _read_table_form(self, with_id: bool = False) -> Table:
        return Table(
            id=self._form_id(self.table_id_var, "стол") if with_id else None,
            number=self._positive_int(self.table_number_var.get(), "Номер"),
            capacity=self._positive_int(self.table_capacity_var.get(), "Вместимость"),
            location=self.table_location_var.get().strip() or None,
            is_active=self.table_active_var.get(),
        )

    def _read_booking_form(self, with_id: bool = False) -> Booking:
        user_id = self.booking_user_ids.get(self.booking_user_var.get())
        table_id = self.booking_table_ids.get(self.booking_table_var.get())
        if user_id is None:
            raise ValueError("Выберите пользователя")
        if table_id is None:
            raise ValueError("Выберите стол")

        try:
            booking_date = date.fromisoformat(self.booking_date_var.get().strip())
            start_time = time.fromisoformat(self.booking_start_var.get().strip())
            end_time = time.fromisoformat(self.booking_end_var.get().strip())
        except ValueError as exc:
            raise ValueError("Проверьте дату и время: ГГГГ-ММ-ДД, ЧЧ:ММ") from exc
        if end_time <= start_time:
            raise ValueError("Время окончания должно быть позже времени начала")

        return Booking(
            id=self._form_id(self.booking_id_var, "бронирование") if with_id else None,
            user_id=user_id,
            table_id=table_id,
            booking_date=booking_date,
            start_time=start_time,
            end_time=end_time,
            guests_count=self._positive_int(self.booking_guests_var.get(), "Гостей"),
            status=self.booking_status_var.get(),
        )

    def add_user(self) -> None:
        user = self._call(self._read_user_form)
        if user is None or self._call(create_user, self.db, user) is None:
            return
        self.clear_user_form()
        self.refresh_all()
        self.status_var.set("Пользователь добавлен")

    def save_user(self) -> None:
        user = self._call(self._read_user_form, with_id=True)
        if user is None or not self._call(update_user, self.db, user):
            return
        self.refresh_all()
        self.status_var.set("Пользователь обновлён")

    def remove_user(self) -> None:
        user_id = self._call(self._form_id, self.user_id_var, "пользователя")
        if user_id is None or not messagebox.askyesno(
            "Удаление пользователя",
            "Удалить пользователя и все его бронирования?",
            parent=self.root,
        ):
            return
        if not self._call(delete_user, self.db, user_id):
            return
        self.clear_user_form()
        self.clear_booking_form()
        self.refresh_all()
        self.status_var.set("Пользователь удалён")

    def clear_user_form(self) -> None:
        self._clear_selection(self.users_tree)
        for variable in (
            self.user_id_var,
            self.user_name_var,
            self.user_email_var,
            self.user_password_var,
            self.user_phone_var,
        ):
            variable.set("")
        self.user_role_var.set("client")
        self.user_active_var.set(True)

    def _load_selected_user(self, _event=None) -> None:
        selected = self.users_tree.selection()
        if not selected:
            return
        user_id = int(self.users_tree.item(selected[0], "values")[0])
        user = self.users_by_id[user_id]
        self.user_id_var.set(str(user.id))
        self.user_name_var.set(user.name)
        self.user_email_var.set(user.email)
        self.user_password_var.set(user.password)
        self.user_phone_var.set(user.phone or "")
        self.user_role_var.set(user.role)
        self.user_active_var.set(user.is_active)

    def add_table(self) -> None:
        table = self._call(self._read_table_form)
        if table is None or self._call(create_table, self.db, table) is None:
            return
        self.clear_table_form()
        self.refresh_all()
        self.status_var.set("Стол добавлен")

    def save_table(self) -> None:
        table = self._call(self._read_table_form, with_id=True)
        if table is None or not self._call(update_table, self.db, table):
            return
        self.refresh_all()
        self.status_var.set("Стол обновлён")

    def remove_table(self) -> None:
        table_id = self._call(self._form_id, self.table_id_var, "стол")
        if table_id is None or not messagebox.askyesno(
            "Удаление стола",
            "Удалить стол и все его бронирования?",
            parent=self.root,
        ):
            return
        if not self._call(delete_table, self.db, table_id):
            return
        self.clear_table_form()
        self.clear_booking_form()
        self.refresh_all()
        self.status_var.set("Стол удалён")

    def clear_table_form(self) -> None:
        self._clear_selection(self.tables_tree)
        self.table_id_var.set("")
        self.table_number_var.set("")
        self.table_capacity_var.set("2")
        self.table_location_var.set("")
        self.table_active_var.set(True)

    def _load_selected_table(self, _event=None) -> None:
        selected = self.tables_tree.selection()
        if not selected:
            return
        table_id = int(self.tables_tree.item(selected[0], "values")[0])
        table = self.tables_by_id[table_id]
        self.table_id_var.set(str(table.id))
        self.table_number_var.set(str(table.number))
        self.table_capacity_var.set(str(table.capacity))
        self.table_location_var.set(table.location or "")
        self.table_active_var.set(table.is_active)

    def check_availability(self) -> None:
        booking = self._call(self._read_booking_form, with_id=bool(self.booking_id_var.get()))
        if booking is None:
            return
        available = self._call(
            check_table_availability,
            self.db,
            booking.table_id,
            booking.booking_date,
            booking.start_time,
            booking.end_time,
            booking.id,
        )
        if available is None:
            return
        if available:
            self.status_var.set("Стол доступен на выбранное время")
            messagebox.showinfo("Доступность", "Стол доступен", parent=self.root)
        else:
            self.status_var.set("Стол занят на выбранное время")
            messagebox.showwarning("Доступность", "Стол уже забронирован", parent=self.root)

    def add_booking(self) -> None:
        booking = self._call(self._read_booking_form)
        if booking is None or self._call(create_booking, self.db, booking) is None:
            return
        self.clear_booking_form()
        self.refresh_all()
        self.status_var.set("Бронирование добавлено")

    def save_booking(self) -> None:
        booking = self._call(self._read_booking_form, with_id=True)
        if booking is None or not self._call(update_booking, self.db, booking):
            return
        self.refresh_all()
        self.status_var.set("Бронирование обновлено")

    def remove_booking(self) -> None:
        booking_id = self._call(self._form_id, self.booking_id_var, "бронирование")
        if booking_id is None or not messagebox.askyesno(
            "Удаление бронирования",
            "Удалить выбранное бронирование?",
            parent=self.root,
        ):
            return
        if not self._call(delete_booking, self.db, booking_id):
            return
        self.clear_booking_form()
        self.refresh_all()
        self.status_var.set("Бронирование удалено")

    def clear_booking_form(self) -> None:
        self._clear_selection(self.bookings_tree)
        self.booking_id_var.set("")
        self.booking_user_var.set("")
        self.booking_table_var.set("")
        self.booking_date_var.set((date.today() + timedelta(days=1)).isoformat())
        self.booking_start_var.set("18:00")
        self.booking_end_var.set("20:00")
        self.booking_guests_var.set("2")
        self.booking_status_var.set("confirmed")

    def _load_selected_booking(self, _event=None) -> None:
        selected = self.bookings_tree.selection()
        if not selected:
            return
        booking_id = int(self.bookings_tree.item(selected[0], "values")[0])
        booking = self.bookings_by_id[booking_id]
        self.booking_id_var.set(str(booking.id))
        self.booking_user_var.set(self.booking_user_labels[booking.user_id])
        self.booking_table_var.set(self.booking_table_labels[booking.table_id])
        self.booking_date_var.set(booking.booking_date.isoformat())
        self.booking_start_var.set(booking.start_time.strftime("%H:%M"))
        self.booking_end_var.set(booking.end_time.strftime("%H:%M"))
        self.booking_guests_var.set(str(booking.guests_count))
        self.booking_status_var.set(booking.status)
