from pathlib import Path
from io import BytesIO
from uuid import uuid4
from typing import List

from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, Session
from PIL import Image

# База данных и папка для загрузки файлов.
folder = Path(__file__).resolve().parent
uploads = folder / "uploads"
uploads.mkdir(exist_ok=True)

engine = create_engine(f"sqlite:///{(folder / 'items.db').as_posix()}")
Base = declarative_base()


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)


Base.metadata.create_all(engine)


# ========== Pydantic-схемы для CRUD (задание 1) ==========
class ItemData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)


class ItemResponse(ItemData):
    id: int
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


# ========== Pydantic-модели User и Item (задание 2) ==========
class ItemModel(BaseModel):
    """Модель предмета для вложенного списка у пользователя."""
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)


class User(BaseModel):
    """Пользователь с набором предметов (список items)."""
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    items: List[ItemModel] = []


app = FastAPI()
app.mount("/static", StaticFiles(directory=folder / "static"), name="static")
app.mount("/uploads", StaticFiles(directory=uploads), name="uploads")
templates = Jinja2Templates(directory=folder / "templates")


# ========== CRUD-роуты для items (задание 1) ==========

@app.post("/items/", response_model=ItemResponse, status_code=201)
def create_item(data: ItemData):
    with Session(engine) as db:
        item = Item(name=data.name, description=data.description)
        db.add(item)
        db.commit()
        db.refresh(item)
        return item


@app.get("/items/", response_model=list[ItemResponse])
def get_items():
    with Session(engine) as db:
        return db.query(Item).all()


@app.get("/items/{item_id}", response_model=ItemResponse)
def get_item(item_id: int):
    with Session(engine) as db:
        item = db.get(Item, item_id)
        if item is None:
            raise HTTPException(404, "Предмет не найден")
        return item


@app.put("/items/{item_id}", response_model=ItemResponse)
def update_item(item_id: int, data: ItemData):
    with Session(engine) as db:
        item = db.get(Item, item_id)
        if item is None:
            raise HTTPException(404, "Предмет не найден")
        item.name = data.name
        item.description = data.description
        db.commit()
        db.refresh(item)
        return item


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    with Session(engine) as db:
        item = db.get(Item, item_id)
        if item is None:
            raise HTTPException(404, "Предмет не найден")
        db.delete(item)
        db.commit()
        return {"message": "Предмет удалён"}


# ========== Главная страница (шаблоны + статика) ==========
@app.get("/")
def index(request: Request):
    images = sorted(uploads.iterdir())
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"items": get_items(), "images": images},
    )


# ========== Загрузка PNG / JPG (задание 1) ==========
@app.post("/upload")
def upload_file(file: UploadFile = File(...)):
    extension = Path(file.filename or "").suffix.lower()
    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}

    if extension not in formats:
        raise HTTPException(415, "Можно загружать только PNG и JPG")

    data = file.file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Максимальный размер — 5 МБ")

    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != formats[extension]:
                raise ValueError()
            if image.width * image.height > 25_000_000:
                raise ValueError()
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "Некорректное изображение")

    filename = uuid4().hex + extension
    (uploads / filename).write_bytes(data)
    return RedirectResponse("/#files", status_code=303)


# ========== Вывод пользователя на фронтенде (задание 2) ==========
@app.get("/user")
def show_user(request: Request):
    """Передаём модель User с вложенным списком items в шаблон."""
    user = User(
        name="Иван Иванов",
        items=[
            ItemModel(name="Ноутбук", description="Рабочий"),
            ItemModel(name="Книга", description="Python Cookbook"),
            ItemModel(name="Кружка", description="Любимая"),
            ItemModel(name="Наушники", description="Беспроводные"),
        ],
    )
    return templates.TemplateResponse(
        request=request,
        name="user.html",
        context={"user": user},
    )
