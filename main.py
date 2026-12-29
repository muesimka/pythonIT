import uvicorn
from pydantic import BaseModel
from fastapi import FastAPI, Request, UploadFile, File, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import List, Annotated
from sqlmodel import Field, Session, SQLModel, create_engine, select

from services.redis_stats import (
    is_redis_connected,
    init_visits,
    get_visits,
    increment_visit,
)

app = FastAPI(
    title="SitePulse / FastAPI + SQLModel + Redis",
    description="Учебный проект: CRUD items (in-memory), Heroes (SQLModel + SQLite), счётчик посещений через Redis",
    version="1.0.0",
)

# ==================== Pydantic-модели (старый in-memory CRUD) ====================

class Item(BaseModel):
    name: str
    price: float


class User(BaseModel):
    name: str
    items: dict[int, Item]


class Admin(User):
    password: str


# Temporary in-memory storage
items: dict[int, Item] = {}
user = User(name="Base", items=items)

# ==================== SQLModel — Hero (SQLite) ====================

class Hero(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    age: int | None = Field(default=None, index=True)
    secret_name: str


sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

# ==================== Статика и шаблоны ====================

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ==================== Главная страница + Redis ====================

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    connected = is_redis_connected()
    if connected:
        increment_visit()
        count_visits = get_visits()
        redis_status = "Redis подключён"
    else:
        count_visits = "Пока эта функция не доступна"
        redis_status = "Redis недоступен"

    message = user.items
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "message": message,
            "redis_status": redis_status,
            "visit_count": count_visits,
        },
    )


# ==================== Загрузка файлов ====================

@app.post("/upload/")
async def upload_files(
    files: Annotated[List[UploadFile], File(description="Upload multiple files")]
):
    results = []
    for file in files:
        content = await file.read()
        with open(file.filename, "wb") as f:
            f.write(content)
        results.append({"filename": file.filename, "size": len(content)})
    return {"message": "Files uploaded successfully", "files": results}


# ==================== CRUD Items (in-memory) ====================

@app.post("/items/")
async def create_item(item: Item):
    item_id = len(items) + 1
    items[item_id] = item
    user.items[item_id] = item
    return {"id": item_id, "item": item}


@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return items[item_id]


@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    if item_id in items:
        items[item_id] = item
        return {"message": "Item updated", "item": item}
    raise HTTPException(status_code=404, detail="Item not found")


@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    if item_id in items:
        deleted_item = items.pop(item_id)
        return {"message": "Item deleted", "item": deleted_item}
    raise HTTPException(status_code=404, detail="Item not found")


# ==================== 4 роута Heroes (SQLModel + SQLite) ====================

@app.post("/heroes/", response_model=Hero)
def create_hero(hero: Hero, session: SessionDep) -> Hero:
    """Создать нового героя"""
    session.add(hero)
    session.commit()
    session.refresh(hero)
    return hero


@app.get("/heroes/", response_model=list[Hero])
def read_heroes(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[Hero]:
    """Получить список героев"""
    heroes = session.exec(select(Hero).offset(offset).limit(limit)).all()
    return heroes


@app.get("/heroes/{hero_id}", response_model=Hero)
def read_hero(hero_id: int, session: SessionDep) -> Hero:
    """Получить героя по id"""
    hero = session.get(Hero, hero_id)
    if not hero:
        raise HTTPException(status_code=404, detail="Hero not found")
    return hero


@app.delete("/heroes/{hero_id}")
def delete_hero(hero_id: int, session: SessionDep):
    """Удалить героя по id"""
    hero = session.get(Hero, hero_id)
    if not hero:
        raise HTTPException(status_code=404, detail="Hero not found")
    session.delete(hero)
    session.commit()
    return {"ok": True}


# ==================== Startup ====================

@app.on_event("startup")
def startup_event():
    init_visits()
    create_db_and_tables()


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=11000)
