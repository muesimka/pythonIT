import redis
from redis.exceptions import ConnectionError, TimeoutError, RedisError

# Подключение к Redis-серверу (localhost:6379, без пароля)
r = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True,
    socket_timeout=2,
    socket_connect_timeout=2,
)


def is_redis_connected() -> bool:
    """Проверить доступность Redis. Возвращает True/False, не бросает исключения."""
    try:
        return bool(r.ping())
    except (ConnectionError, TimeoutError, RedisError, OSError):
        return False


def init_visits() -> None:
    """При старте: убедиться, что ключ счётчика существует."""
    if not is_redis_connected():
        return
    try:
        if r.get("server:visits_count") is None:
            r.set("server:visits_count", 0)
    except (ConnectionError, TimeoutError, RedisError):
        pass


def increment_visit():
    """Инкрементировать счётчик посещений. None, если Redis недоступен."""
    if not is_redis_connected():
        return None
    try:
        return r.incr("server:visits_count")
    except (ConnectionError, TimeoutError, RedisError):
        return None


def get_visits():
    """Получить текущее значение счётчика или сообщение об ошибке."""
    if not is_redis_connected():
        return "Пока эта функция не доступна"
    try:
        count = r.get("server:visits_count")
        return int(count) if count is not None else 0
    except (ConnectionError, TimeoutError, RedisError):
        return "Пока эта функция не доступна"
