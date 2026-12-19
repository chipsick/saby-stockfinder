# StockFinder

Настольное приложение для учёта товаров и мест хранения на складе (Python, PostgreSQL, CustomTkinter).

## Структура проекта

- `app.py` — графический интерфейс (CustomTkinter).
- `models/` — репозитории для работы с БД (`ProductRepository`, `LocationRepository`, `StockRepository`).
- `services/` — валидация входных данных (`validators.py`) и логика складских операций (`WarehouseService`).
- `tests/` — unit-тесты (`pytest`).
- `db.py` — подключение к PostgreSQL.
- `schema.py`, `seed.py` — создание таблиц и начальное заполнение справочников.

## Требования

- Python 3.10+
- PostgreSQL

## Установка и запуск

1. Клонируйте репозиторий и установите зависимости:

```bash
pip install customtkinter psycopg[binary] pytest
```

2. Создайте базу данных в PostgreSQL (по умолчанию `stockfinder`).

3. При необходимости задайте переменные окружения для подключения к БД (значения по умолчанию указаны в `db.py`):

- `SF_DB_HOST` (по умолчанию `localhost`)
- `SF_DB_PORT` (по умолчанию `5432`)
- `SF_DB_NAME` (по умолчанию `stockfinder`)
- `SF_DB_USER` (по умолчанию `postgres`)
- `SF_DB_PASSWORD` (по умолчанию `postgres`)

Пример для PowerShell:

```powershell
$env:SF_DB_PASSWORD="your_password"
```

4. Создайте таблицы и заполните справочники:

```bash
python schema.py
python seed.py
```

5. Запустите приложение:

```bash
python app.py
```

## Тесты

```bash
python -m pytest
```
