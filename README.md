# FastAPI + SQLModel + Redis (SitePulse)

Учебный проект курса «Управление программными проектами» — приложение на FastAPI с:

- счётчиком посещений через **Redis**;
- CRUD элементов в памяти (**Items**);
- полноценным CRUD героев через **SQLModel + SQLite** (задание по SQLModel и тестированию через Swagger UI);
- загрузкой файлов;
- HTML-шаблоном главной страницы.

---

## Что умеет приложение

| Метод   | Путь                  | Описание                                      | Хранилище      |
|---------|-----------------------|-----------------------------------------------|----------------|
| GET     | `/`                   | Главная страница + счётчик посещений Redis    | Redis + HTML   |
| POST    | `/upload/`            | Загрузка нескольких файлов                    | Файловая система |
| POST    | `/items/`             | Создать элемент (name, price)                 | In-memory      |
| GET     | `/items/{item_id}`    | Получить элемент по id                        | In-memory      |
| PUT     | `/items/{item_id}`    | Обновить элемент                              | In-memory      |
| DELETE  | `/items/{item_id}`    | Удалить элемент                               | In-memory      |
| **POST**    | **`/heroes/`**            | **Создать героя** (name, secret_name, age)    | **SQLite (SQLModel)** |
| **GET**     | **`/heroes/`**            | **Список героев** (offset, limit)             | **SQLite (SQLModel)** |
| **GET**     | **`/heroes/{hero_id}`**   | **Получить героя по id**                      | **SQLite (SQLModel)** |
| **DELETE**  | **`/heroes/{hero_id}`**   | **Удалить героя**                             | **SQLite (SQLModel)** |

Именно **4 роута `/heroes/...`** нужны для сдачи домашнего задания.

---

## Структура проекта

```
pythonIT-FastAPI-SQLModel/
├── main.py                 # Всё приложение: роуты, модели, SQLModel, Redis
├── requirements.txt
├── README.md
├── database.db             # Создаётся автоматически при первом запуске (SQLite)
├── services/
│   ├── __init__.py
│   └── redis_stats.py      # Подключение к Redis, счётчик посещений
├── static/
│   └── styles.css
└── templates/
    └── index.html          # Главная страница
```

---

## Установка и запуск

### 1. Зависимости

```bash
cd pythonIT-FastAPI-SQLModel
pip install -r requirements.txt
```

### 2. Redis (опционально)

Счётчик посещений работает только если Redis запущен на `localhost:6379`.  
Если Redis нет — приложение всё равно стартует, просто покажет «Redis недоступен».

```bash
# пример запуска Redis (если установлен)
redis-server
```

### 3. Запуск сервера

```bash
uvicorn main:app --reload --port 11000
```

или

```bash
python main.py
```

Открыть:

- Главная страница: http://127.0.0.1:11000/
- **Swagger UI (документация + тестирование):** http://127.0.0.1:11000/docs
- ReDoc: http://127.0.0.1:11000/redoc

---

## Как проверить задание (SQLModel + Swagger UI)

1. Откройте http://127.0.0.1:11000/docs
2. Найдите группу **heroes** — там должны быть **4 роута**:
   - `POST /heroes/`
   - `GET /heroes/`
   - `GET /heroes/{hero_id}`
   - `DELETE /heroes/{hero_id}`
3. Раскройте `POST /heroes/` → **Try it out** → вставьте тело:

```json
{
  "name": "Deadpond",
  "secret_name": "Dive Wilson",
  "age": 30
}
```

4. Нажмите **Execute**. Должен вернуться **код 200** и созданный герой с `id`.
5. Сделайте скриншоты:
   - код в IDE (модель `Hero` + 4 роута);
   - страница `/docs` с успешным запросом `POST /heroes/` (код 200).

---

## Модель Hero (SQLModel)

```python
class Hero(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    age: int | None = Field(default=None, index=True)
    secret_name: str
```

База данных — файл `database.db` (SQLite). Таблицы создаются автоматически при старте приложения.

---

## Технологии

- **FastAPI** — веб-фреймворк
- **SQLModel** — модели + ORM (Pydantic + SQLAlchemy)
- **SQLite** — база данных для героев
- **Redis** — счётчик посещений
- **Pydantic** — валидация данных
- **Jinja2** — HTML-шаблоны
- **Uvicorn** — ASGI-сервер

---

## Задание (из курса)

Реализовано по официальной документации:

- https://fastapi.tiangolo.com/tutorial/sql-databases/
- Раздел SQLModel: https://sqlmodel.tiangolo.com/

В итоге на странице Swagger UI `/docs` есть **4 роута** для работы с героями, и можно протестировать сохранение героя (POST → 200).
