# FastAPI + Redis

Приложение на FastAPI с подсчётом посещений через Redis.

## Запуск

```bash
# Redis должен быть запущен на localhost:6379
pip install -r requirements.txt
uvicorn main:app --reload --port 11000
```

Открыть: http://127.0.0.1:11000/

## Структура

```
fastApi-main/
├── main.py
├── requirements.txt
├── services/
│   ├── __init__.py
│   └── redis_stats.py
├── static/
│   └── styles.css
└── templates/
    └── index.html
```

## API

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/` | Главная страница, счётчик посещений |
| POST | `/items/` | Создать элемент |
| GET | `/items/{id}` | Получить элемент |
| PUT | `/items/{id}` | Обновить элемент |
| DELETE | `/items/{id}` | Удалить элемент |
| POST | `/upload/` | Загрузка файлов |
