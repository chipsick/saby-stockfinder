# StockFinder

Настольное приложение для учёта товаров и мест хранения на складе (Python, PostgreSQL, CustomTkinter).

## Требования

- Python 3.10+
- PostgreSQL 16 (служба должна быть запущена перед инициализацией БД и запуском приложения)

## Установка и запуск

1. Клонируйте репозиторий и перейдите в его каталог:

```bash
git clone <URL_РЕПОЗИТОРИЯ>
cd stockfinder
```

2. Создайте и активируйте виртуальное окружение (Windows / PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Установите зависимости:

```bash
pip install customtkinter psycopg[binary] pytest
```

*(Если в репозитории есть `requirements.txt`, можно использовать `pip install -r requirements.txt`.)*

4. Запустите службу PostgreSQL (например, `postgresql-x64-16` в `services.msc` или от имени администратора `Start-Service postgresql-x64-16`) и создайте базу данных `stockfinder`, если её ещё нет.

5. При необходимости задайте переменные окружения для подключения к БД (значения по умолчанию указаны в `db.py`):

- `SF_DB_HOST` (по умолчанию `localhost`)
- `SF_DB_PORT` (по умолчанию `5432`)
- `SF_DB_NAME` (по умолчанию `stockfinder`)
- `SF_DB_USER` (по умолчанию `postgres`)
- `SF_DB_PASSWORD` (по умолчанию `postgres`)

Пример для PowerShell:

```powershell
$env:SF_DB_PASSWORD="your_password"
```

6. Создайте таблицы и заполните справочники:

```bash
python schema.py
python seed.py
```

> Внимание: `seed.py` выполняет `TRUNCATE ... RESTART IDENTITY CASCADE` и полностью очищает текущие остатки и журнал операций.

7. Запустите приложение:

```bash
python app.py
```

После открытия окна данные подтягиваются кнопками «Все остатки» / «Обновить» или при переходе во вкладки «Справочник товаров» и «Аналитика и журнал».

## Тесты

```bash
python -m pytest
```

## Структура проекта

- `app.py` — графический интерфейс (CustomTkinter).
- `models/` — репозитории для работы с БД (`ProductRepository`, `LocationRepository`, `StockRepository`).
- `services/` — валидация входных данных (`validators.py`) и логика складских операций (`WarehouseService`).
- `tests/` — unit-тесты (`pytest`).
- `db.py` — подключение к PostgreSQL.
- `schema.py`, `seed.py` — создание таблиц и начальное заполнение справочников.
