from pathlib import Path
import threading
from tkinter import messagebox
import customtkinter as ctk

from services.warehouse_service import WarehouseService

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class StockFinderApp(ctk.CTk):
    """Главное окно приложения StockFinder для учёта товаров и мест хранения."""

    def __init__(self, service: WarehouseService | None = None) -> None:
        """Инициализирует интерфейс и сервис складских операций.

        Args:
            service (WarehouseService | None): Экземпляр сервиса. Если не передан,
                создаётся новый сервис по умолчанию.
        """
        super().__init__()
        self.service = service or WarehouseService()
        self.io_lock = threading.Lock()

        self.title("StockFinder — Учёт расположения товаров")
        self.geometry("1180x740")
        self.minsize(960, 620)
        self._load_icon()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.product_ids: dict[str, int] = {}
        self.location_ids: dict[str, int] = {}
        self.supplier_ids: dict[str, int] = {}

        self._make_sidebar()
        self._make_pages()
        self.open_search()

    def _load_icon(self) -> None:
        """Загружает иконку окна из папки assets, если файл существует."""
        ico = Path(__file__).resolve().parent / "assets" / "stockfinder.ico"
        if ico.exists():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass

    def _show_error(self, title: str, message: str) -> None:
        """Показывает модальное окно ошибки в главном потоке UI."""
        messagebox.showerror(title, message)

    def _run_bg(self, fn, on_ok, on_err=None, err_title: str = "Ошибка") -> None:
        """Выполняет функцию работы с БД в фоне и возвращает результат в UI-поток.

        Args:
            fn: Функция без аргументов, возвращающая результат.
            on_ok: Колбэк успешного завершения.
            on_err: Опциональный обработчик исключения.
            err_title: Заголовок окна ошибки по умолчанию.
        """
        def task() -> None:
            with self.io_lock:
                try:
                    res = fn()
                except Exception as exc:
                    if on_err is not None:
                        self.after(0, lambda e=exc: on_err(e))
                    else:
                        msg = str(exc)
                        self.after(0, lambda m=msg: self._show_error(err_title, m))
                    return
            self.after(0, lambda r=res: on_ok(r))

        threading.Thread(target=task, daemon=True).start()

    def _make_sidebar(self) -> None:
        """Создаёт боковое меню навигации."""
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#16181d")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        ctk.CTkLabel(
            self.sidebar,
            text="StockFinder",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#4ea8de",
        ).grid(row=0, column=0, padx=20, pady=(26, 4), sticky="w")

        ctk.CTkLabel(
            self.sidebar,
            text="Склад и места хранения",
            font=ctk.CTkFont(size=12),
            text_color="#8a93a2",
        ).grid(row=1, column=0, padx=20, pady=(0, 22), sticky="w")

        self.menu_btns: dict[str, ctk.CTkButton] = {}
        tabs = [
            ("search", "Поиск и остатки", self.open_search),
            ("placement", "Размещение и приход", self.open_placement),
            ("catalog", "Справочник товаров", self.open_catalog),
            ("analytics", "Аналитика и журнал", self.open_analytics),
        ]
        for idx, (key, title, cb) in enumerate(tabs, start=2):
            btn = ctk.CTkButton(
                self.sidebar,
                text=title,
                height=40,
                anchor="w",
                corner_radius=8,
                font=ctk.CTkFont(size=14),
                fg_color="transparent",
                hover_color="#252932",
                command=cb,
            )
            btn.grid(row=idx, column=0, padx=12, pady=4, sticky="ew")
            self.menu_btns[key] = btn

    def _make_pages(self) -> None:
        """Создаёт контейнер и все страницы интерфейса."""
        self.container = ctk.CTkFrame(self, corner_radius=0, fg_color="#0f1115")
        self.container.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        self.page_search = ctk.CTkFrame(self.container, fg_color="transparent")
        self.page_placement = ctk.CTkFrame(self.container, fg_color="transparent")
        self.page_catalog = ctk.CTkFrame(self.container, fg_color="transparent")
        self.page_analytics = ctk.CTkFrame(self.container, fg_color="transparent")

        self._build_search_page()
        self._build_placement_page()
        self._build_catalog_page()
        self._build_analytics_page()

    def _switch_page(self, active: str, page: ctk.CTkFrame) -> None:
        """Переключает активную вкладку и подсвечивает кнопку меню."""
        for p in (self.page_search, self.page_placement, self.page_catalog, self.page_analytics):
            p.pack_forget()
        for k, b in self.menu_btns.items():
            b.configure(fg_color="#252932" if k == active else "transparent")
        page.pack(fill="both", expand=True)

    def open_search(self) -> None:
        """Открывает вкладку поиска и остатков."""
        self._switch_page("search", self.page_search)

    def open_placement(self) -> None:
        """Открывает вкладку размещения и обновляет выпадающие списки."""
        self._switch_page("placement", self.page_placement)
        self._reload_combos()

    def open_catalog(self) -> None:
        """Открывает справочник товаров и обновляет данные."""
        self._switch_page("catalog", self.page_catalog)
        self.refresh_catalog()

    def open_analytics(self) -> None:
        """Открывает аналитику и журнал операций."""
        self._switch_page("analytics", self.page_analytics)
        self.refresh_analytics()

    def _build_search_page(self) -> None:
        """Собирает элементы вкладки поиска."""
        ctk.CTkLabel(
            self.page_search,
            text="Поиск расположения товара",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w", pady=(0, 14))

        bar = ctk.CTkFrame(self.page_search, fg_color="#181b22", corner_radius=10)
        bar.pack(fill="x", pady=(0, 14), padx=2, ipady=10)

        self.query_input = ctk.CTkEntry(
            bar,
            placeholder_text="Название или SKU (напр. Бинт, SKU-006)...",
            width=340,
            height=36,
            font=ctk.CTkFont(size=13),
        )
        self.query_input.pack(side="left", padx=(14, 8))
        self.query_input.bind("<Return>", lambda _e: self.search_by_query())

        ctk.CTkButton(
            bar,
            text="Найти",
            width=110,
            height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.search_by_query,
        ).pack(side="left", padx=(0, 16))

        self.id_input = ctk.CTkEntry(
            bar,
            placeholder_text="ID товара",
            width=120,
            height=36,
            font=ctk.CTkFont(size=13),
        )
        self.id_input.pack(side="left", padx=(0, 8))
        self.id_input.bind("<Return>", lambda _e: self.search_by_id())

        ctk.CTkButton(
            bar,
            text="По ID",
            width=80,
            height=36,
            fg_color="#2a6f97",
            hover_color="#1d5473",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.search_by_id,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            bar,
            text="Все остатки",
            width=115,
            height=36,
            fg_color="#2b303c",
            hover_color="#373d4c",
            command=self.show_all_stocks,
        ).pack(side="right", padx=14)

        self.results_box = ctk.CTkScrollableFrame(self.page_search, fg_color="transparent")
        self.results_box.pack(fill="both", expand=True)
        self._show_hint("Введите название, SKU или ID либо нажмите «Все остатки»")

    def _clear_results(self) -> None:
        """Очищает область результатов поиска."""
        for w in self.results_box.winfo_children():
            w.destroy()

    def _show_hint(self, text: str) -> None:
        """Показывает подсказку или сообщение об отсутствии результатов."""
        self._clear_results()
        ctk.CTkLabel(
            self.results_box,
            text=text,
            font=ctk.CTkFont(size=14),
            text_color="#8a93a2",
        ).pack(pady=30)

    def search_by_query(self) -> None:
        """Запускает поиск товаров по названию или SKU."""
        q = self.query_input.get().strip()
        if not q:
            messagebox.showwarning("Внимание", "Введите название или SKU")
            return
        self._run_bg(
            lambda: self.service.search_products_with_locations(q),
            lambda rows: self._draw_search_rows(rows, f"По запросу «{q}» ничего не найдено"),
            err_title="Ошибка поиска",
        )

    def show_all_stocks(self) -> None:
        """Загружает все строки остатков по товарам."""
        self._run_bg(
            lambda: self.service.search_products_with_locations(""),
            lambda rows: self._draw_search_rows(rows, "В базе пока нет товаров"),
            err_title="Ошибка загрузки",
        )

    def search_by_id(self) -> None:
        """Запускает поиск расположений товара по числовому ID."""
        raw = self.id_input.get().strip()
        if not raw.isdigit():
            messagebox.showwarning("Некорректный ID", "Введите целое число больше 0")
            return
        self._run_bg(
            lambda: self.service.get_product_locations_by_id(int(raw)),
            self._draw_by_id,
            err_title="Поиск по ID",
        )

    def _draw_search_rows(self, rows: list[dict], empty_text: str) -> None:
        """Отрисовывает карточки найденных товаров и их остатков."""
        self._clear_results()
        if not rows:
            self._show_hint(empty_text)
            return

        for r in rows:
            card = ctk.CTkFrame(self.results_box, fg_color="#181b22", corner_radius=10)
            card.pack(fill="x", pady=5, padx=4)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=16, pady=10, fill="x", expand=True)

            ctk.CTkLabel(
                left,
                text=f"#{r['product_id']} — {r['product_name']} [{r['sku']}]",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#4ea8de",
            ).pack(anchor="w")

            if r["location_id"] is not None:
                loc_info = (
                    f"{r['location_name']} | Зона {r['zone']}, "
                    f"Стеллаж {r['rack']}, Полка {r['shelf']}, Ячейка {r['cell']}"
                )
            else:
                loc_info = "Место хранения не указано"

            ctk.CTkLabel(
                left,
                text=loc_info,
                font=ctk.CTkFont(size=13),
                text_color="#b8c0cc",
            ).pack(anchor="w", pady=(3, 0))

            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=16, pady=10)

            qty = r["quantity"]
            ctk.CTkLabel(
                right,
                text=f"{qty} {r['unit']}",
                font=ctk.CTkFont(size=18, weight="bold"),
                text_color="#52b788" if qty > 0 else "#e07a5f",
            ).pack(anchor="e")

            if r["location_id"] is not None and qty > 0:
                ctk.CTkButton(
                    right,
                    text="Списать 1",
                    width=90,
                    height=26,
                    fg_color="#3b2328",
                    hover_color="#592e36",
                    text_color="#ff9aa2",
                    font=ctk.CTkFont(size=12),
                    command=lambda pid=r["product_id"], lid=r["location_id"]: self._take_one(pid, lid),
                ).pack(anchor="e", pady=(6, 0))

    def _draw_by_id(self, data: dict) -> None:
        """Отрисовывает карточку товара и список мест хранения."""
        self._clear_results()
        prod = data["product"]
        locs = data["locations"]

        top_card = ctk.CTkFrame(self.results_box, fg_color="#181b22", corner_radius=10)
        top_card.pack(fill="x", pady=(0, 12), padx=4)

        ctk.CTkLabel(
            top_card,
            text=f"Товар #{prod['product_id']}: {prod['name']} ({prod['sku']})",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#4ea8de",
        ).pack(anchor="w", padx=16, pady=(12, 4))

        meta = (
            f"Категория: {prod['category'] or '—'} | Поставщик: {prod['supplier_name'] or 'Не указан'} | "
            f"Цена: {float(prod['price']):.2f} ₽ | Остаток: {data['total_quantity']} {prod['unit']}"
        )
        ctk.CTkLabel(
            top_card,
            text=meta,
            font=ctk.CTkFont(size=13),
            text_color="#b8c0cc",
        ).pack(anchor="w", padx=16, pady=(0, 12))

        if not locs:
            ctk.CTkLabel(
                self.results_box,
                text="Товар пока не размещён на складе.",
                font=ctk.CTkFont(size=14),
                text_color="#8a93a2",
            ).pack(pady=16)
            return

        for loc in locs:
            row = ctk.CTkFrame(self.results_box, fg_color="#1e222b", corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)

            txt = (
                f"{loc['location_name']} — Зона {loc['zone']}, Стеллаж {loc['rack']}, "
                f"Полка {loc['shelf']}, Ячейка {loc['cell']}"
            )
            ctk.CTkLabel(row, text=txt, font=ctk.CTkFont(size=13)).pack(side="left", padx=14, pady=10)
            ctk.CTkLabel(
                row,
                text=f"{loc['quantity']} {prod['unit']}",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#52b788",
            ).pack(side="right", padx=14, pady=10)

    def _take_one(self, product_id: int, location_id: int) -> None:
        """Списывает 1 единицу товара из указанного места и обновляет список."""
        def run() -> list[dict]:
            self.service.remove_stock(product_id, location_id, 1)
            q = self.query_input.get().strip()
            return self.service.search_products_with_locations(q)

        self._run_bg(
            run,
            lambda rows: self._draw_search_rows(rows, "Список пуст"),
            err_title="Ошибка списания",
        )

    def _build_placement_page(self) -> None:
        """Собирает формы размещения остатков, создания товаров и мест."""
        ctk.CTkLabel(
            self.page_placement,
            text="Размещение остатков, товары и места хранения",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w", pady=(0, 14))

        grid = ctk.CTkFrame(self.page_placement, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="col")

        left = ctk.CTkFrame(grid, fg_color="#181b22", corner_radius=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        left.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            left,
            text="Размещение остатка",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#52b788",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(18, 12))

        ctk.CTkLabel(left, text="Товар:").grid(row=1, column=0, sticky="w", padx=(18, 8), pady=8)
        self.combo_prod = ctk.CTkComboBox(left, values=[""], width=280)
        self.combo_prod.grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=8)

        ctk.CTkLabel(left, text="Место хранения:").grid(row=2, column=0, sticky="w", padx=(18, 8), pady=8)
        self.combo_loc = ctk.CTkComboBox(left, values=[""], width=280)
        self.combo_loc.grid(row=2, column=1, sticky="ew", padx=(0, 18), pady=8)

        ctk.CTkLabel(left, text="Количество:").grid(row=3, column=0, sticky="w", padx=(18, 8), pady=8)
        self.qty_input = ctk.CTkEntry(left, placeholder_text="Например: 25")
        self.qty_input.grid(row=3, column=1, sticky="ew", padx=(0, 18), pady=8)

        ctk.CTkButton(
            left,
            text="Сохранить размещение",
            height=38,
            fg_color="#2d6a4f",
            hover_color="#40916c",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.save_placement,
        ).grid(row=4, column=0, columnspan=2, sticky="ew", padx=18, pady=(16, 18))

        right = ctk.CTkFrame(grid, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        right.grid_columnconfigure(0, weight=1)

        prod_box = ctk.CTkFrame(right, fg_color="#181b22", corner_radius=10)
        prod_box.pack(fill="x", pady=(0, 12))
        prod_box.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            prod_box,
            text="Новый товар",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#4ea8de",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 10))

        self.prod_name_in = self._form_row(prod_box, 1, "Название:", "Например: Бинт эластичный")
        self.prod_sku_in = self._form_row(prod_box, 2, "Артикул (SKU):", "Например: SKU-011")
        self.prod_unit_in = self._form_row(prod_box, 3, "Ед. изм.:", "шт / уп / пара")
        self.prod_unit_in.insert(0, "шт")
        self.prod_cat_in = self._form_row(prod_box, 4, "Категория:", "Необязательно")
        self.prod_price_in = self._form_row(prod_box, 5, "Цена (₽):", "0.00")
        self.prod_price_in.insert(0, "0.00")

        ctk.CTkLabel(prod_box, text="Поставщик:").grid(row=6, column=0, sticky="w", padx=(18, 8), pady=6)
        self.combo_sup = ctk.CTkComboBox(prod_box, values=["Не указан"])
        self.combo_sup.grid(row=6, column=1, sticky="ew", padx=(0, 18), pady=6)

        ctk.CTkButton(
            prod_box,
            text="Добавить товар",
            height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.create_product,
        ).grid(row=7, column=0, columnspan=2, sticky="ew", padx=18, pady=(10, 16))

        loc_box = ctk.CTkFrame(right, fg_color="#181b22", corner_radius=10)
        loc_box.pack(fill="x")
        loc_box.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            loc_box,
            text="Новое место хранения",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#f4a261",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 10))

        self.loc_name_in = self._form_row(loc_box, 1, "Название:", "Например: Основной склад")
        self.loc_zr_in = self._form_row(loc_box, 2, "Зона, Стеллаж:", "A, 1")
        self.loc_sc_in = self._form_row(loc_box, 3, "Полка, Ячейка:", "2, 01")

        ctk.CTkButton(
            loc_box,
            text="Добавить место",
            height=36,
            fg_color="#b5651d",
            hover_color="#d47a2a",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.create_location,
        ).grid(row=4, column=0, columnspan=2, sticky="ew", padx=18, pady=(10, 16))

    def _form_row(self, parent: ctk.CTkFrame, row: int, label: str, placeholder: str) -> ctk.CTkEntry:
        """Создаёт строку формы с подписью и полем ввода."""
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="w", padx=(18, 8), pady=6)
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, height=32)
        entry.grid(row=row, column=1, sticky="ew", padx=(0, 18), pady=6)
        return entry

    def _reload_combos(self, sel_prod: int | None = None, sel_loc: int | None = None) -> None:
        """Обновляет списки товаров, мест хранения и поставщиков."""
        def fetch():
            return (
                self.service.list_products(),
                self.service.list_locations(),
                self.service.list_suppliers(),
            )

        def apply(data) -> None:
            prods, locs, sups = data
            self.product_ids = {f"#{p['product_id']} — {p['name']} ({p['sku']})": p["product_id"] for p in prods}
            self.location_ids = {
                f"#{l['location_id']} — {l['name']} [{l['zone']}-{l['rack']}-{l['shelf']}-{l['cell']}]": l["location_id"]
                for l in locs
            }
            self.supplier_ids = {f"#{s['supplier_id']} — {s['name']}": s["supplier_id"] for s in sups}

            p_list = list(self.product_ids.keys()) or ["Нет товаров"]
            l_list = list(self.location_ids.keys()) or ["Нет мест"]
            s_list = ["Не указан"] + list(self.supplier_ids.keys())

            self.combo_prod.configure(values=p_list)
            self.combo_prod.set(next((k for k, v in self.product_ids.items() if v == sel_prod), p_list[0]))

            self.combo_loc.configure(values=l_list)
            self.combo_loc.set(next((k for k, v in self.location_ids.items() if v == sel_loc), l_list[0]))

            self.combo_sup.configure(values=s_list)
            self.combo_sup.set("Не указан")

        self._run_bg(fetch, apply, err_title="Ошибка списков")

    def create_product(self) -> None:
        """Добавляет новый товар через сервис."""
        name = self.prod_name_in.get()
        sku = self.prod_sku_in.get()
        unit = self.prod_unit_in.get()
        cat = self.prod_cat_in.get()
        price = self.prod_price_in.get()
        sup_id = self.supplier_ids.get(self.combo_sup.get())

        def on_done(pid: int) -> None:
            messagebox.showinfo("Готово", f"Товар добавлен (ID {pid})")
            self.prod_name_in.delete(0, "end")
            self.prod_sku_in.delete(0, "end")
            self.prod_cat_in.delete(0, "end")
            self._reload_combos(sel_prod=pid)

        self._run_bg(
            lambda: self.service.add_product(name, sku, unit, cat, supplier_id=sup_id, price=price),
            on_done,
            err_title="Ошибка создания товара",
        )

    def create_location(self) -> None:
        """Добавляет новое место хранения через сервис."""
        loc_name = self.loc_name_in.get()
        zr = self.loc_zr_in.get().split(",")
        zone = zr[0].strip() if len(zr) > 0 else "-"
        rack = zr[1].strip() if len(zr) > 1 else "-"

        sc = self.loc_sc_in.get().split(",")
        shelf = sc[0].strip() if len(sc) > 0 else "-"
        cell = sc[1].strip() if len(sc) > 1 else "-"

        def on_done(lid: int) -> None:
            messagebox.showinfo("Готово", f"Место добавлено (ID {lid})")
            self.loc_name_in.delete(0, "end")
            self.loc_zr_in.delete(0, "end")
            self.loc_sc_in.delete(0, "end")
            self._reload_combos(sel_loc=lid)

        self._run_bg(
            lambda: self.service.add_location(loc_name, zone, rack, shelf, cell),
            on_done,
            err_title="Ошибка добавления места",
        )

    def save_placement(self) -> None:
        """Сохраняет приход товара в выбранное место хранения."""
        pid = self.product_ids.get(self.combo_prod.get())
        lid = self.location_ids.get(self.combo_loc.get())
        if not pid or not lid:
            messagebox.showwarning("Внимание", "Выберите товар и место")
            return

        raw_qty = self.qty_input.get().strip()
        if not raw_qty.isdigit():
            messagebox.showwarning("Внимание", "Введите целое число больше 0")
            return

        def on_done(new_qty: int) -> None:
            messagebox.showinfo("Готово", f"Остаток в месте: {new_qty}")
            self.qty_input.delete(0, "end")

        self._run_bg(
            lambda: self.service.add_stock(pid, lid, int(raw_qty)),
            on_done,
            err_title="Ошибка размещения",
        )

    def _build_catalog_page(self) -> None:
        """Собирает вкладку справочника товаров."""
        top = ctk.CTkFrame(self.page_catalog, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top,
            text="Справочник товаров и поставщиков",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(top, text="Обновить", width=110, command=self.refresh_catalog).pack(side="right")

        self.catalog_box = ctk.CTkScrollableFrame(self.page_catalog, fg_color="#181b22", corner_radius=10)
        self.catalog_box.pack(fill="both", expand=True)

    def refresh_catalog(self) -> None:
        """Обновляет список товаров, поставщиков и суммарных остатков."""
        def render(items: list[dict]) -> None:
            for w in self.catalog_box.winfo_children():
                w.destroy()

            for idx, item in enumerate(items):
                bg = "#1e222b" if idx % 2 == 0 else "#242934"
                row = ctk.CTkFrame(self.catalog_box, fg_color=bg, corner_radius=8)
                row.pack(fill="x", pady=3, padx=6)

                left = f"#{item['product_id']}  |  {item['name']} ({item['sku']})  |  Поставщик: {item['supplier_name']}"
                right = f"Остаток: {item['total_qty']} {item['unit']}  |  Цена: {float(item['price']):.2f} ₽"

                ctk.CTkLabel(row, text=left, font=ctk.CTkFont(size=13)).pack(side="left", padx=14, pady=9)
                ctk.CTkLabel(row, text=right, font=ctk.CTkFont(size=13), text_color="#8ecae6").pack(side="right", padx=14, pady=9)

        self._run_bg(
            self.service.get_products_with_suppliers,
            render,
            err_title="Ошибка справочника",
        )

    def _build_analytics_page(self) -> None:
        """Собирает вкладку аналитики и журнала операций."""
        top = ctk.CTkFrame(self.page_analytics, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top,
            text="Аналитика и журнал операций",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(top, text="Обновить", width=110, command=self.refresh_analytics).pack(side="right")

        kpi = ctk.CTkFrame(self.page_analytics, fg_color="transparent")
        kpi.pack(fill="x", pady=(0, 12))
        kpi.grid_columnconfigure((0, 1, 2), weight=1, uniform="kpi")

        self.kpi_value = self._kpi_card(kpi, 0, "Стоимость остатков", "0.00 ₽", "#52b788")
        self.kpi_units = self._kpi_card(kpi, 1, "Всего единиц на складе", "0", "#4ea8de")
        self.kpi_counts = self._kpi_card(kpi, 2, "Товаров / Мест", "0 / 0", "#f4a261")

        self.analytics_box = ctk.CTkScrollableFrame(self.page_analytics, fg_color="#181b22", corner_radius=10)
        self.analytics_box.pack(fill="both", expand=True)

    def _kpi_card(self, parent: ctk.CTkFrame, col: int, title: str, val: str, color: str) -> ctk.CTkLabel:
        """Создаёт карточку ключевого показателя."""
        card = ctk.CTkFrame(parent, fg_color="#181b22", corner_radius=10)
        card.grid(row=0, column=col, sticky="ew", padx=4)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color="#8a93a2").pack(anchor="w", padx=16, pady=(12, 2))
        lbl = ctk.CTkLabel(card, text=val, font=ctk.CTkFont(size=19, weight="bold"), text_color=color)
        lbl.pack(anchor="w", padx=16, pady=(0, 12))
        return lbl

    def refresh_analytics(self) -> None:
        """Обновляет KPI, список дефицита и последние операции."""
        def fetch():
            return self.service.get_analytics_summary(), self.service.get_recent_operations(limit=15)

        def render(data) -> None:
            summary, ops = data
            for w in self.analytics_box.winfo_children():
                w.destroy()

            self.kpi_value.configure(text=f"{summary['total_value']:,.2f} ₽".replace(",", " "))
            self.kpi_units.configure(text=str(summary["total_units"]))
            self.kpi_counts.configure(text=f"{summary['products_count']} / {summary['locations_count']}")

            ctk.CTkLabel(
                self.analytics_box,
                text="Товары ниже минимального остатка",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#f4a261",
            ).pack(anchor="w", padx=14, pady=(12, 6))

            if not summary["low_stock"]:
                ctk.CTkLabel(self.analytics_box, text="Остатки в норме.", text_color="#8a93a2").pack(anchor="w", padx=14, pady=(0, 8))
            else:
                for item in summary["low_stock"]:
                    ctk.CTkLabel(
                        self.analytics_box,
                        text=f"- {item['name']} ({item['sku']}): {item['current_qty']} при минимуме {item['min_stock']}",
                        font=ctk.CTkFont(size=13),
                    ).pack(anchor="w", padx=18, pady=2)

            ctk.CTkLabel(
                self.analytics_box,
                text="Последние операции",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#4ea8de",
            ).pack(anchor="w", padx=14, pady=(16, 6))

            for op in ops:
                sign = "+" if op["qty_delta"] > 0 else ""
                line = (
                    f"[{op['operation_type']}] {op['product_name']} -> {op['location_name']} "
                    f"({sign}{op['qty_delta']}) | {op['user_login']}"
                )
                ctk.CTkLabel(self.analytics_box, text=line, font=ctk.CTkFont(size=13), text_color="#cfd6e0").pack(
                    anchor="w", padx=18, pady=2
                )

        self._run_bg(fetch, render, err_title="Ошибка аналитики")


if __name__ == "__main__":
    StockFinderApp().mainloop()