from contextlib import asynccontextmanager
import math
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import get_connection, init_db
from .schemas import CategoryCreate, CategoryOut, ProductCreate, ProductUpdate, ProductOut, ProductPage

BASE_DIR = Path(__file__).resolve().parent.parent

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Shop Catalog API",
    description="REST API каталога интернет-магазина: категории, товары, фильтрация и пагинация.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend"), name="static")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "frontend" / "index.html")

def category_exists(category_id: int) -> bool:
    with get_connection() as conn:
        return conn.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone() is not None

@app.get("/api/categories", response_model=list[CategoryOut], tags=["Категории"])
def list_categories():
    with get_connection() as conn:
        rows = conn.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
        return [dict(row) for row in rows]

@app.post("/api/categories", response_model=CategoryOut, status_code=201, tags=["Категории"])
def create_category(payload: CategoryCreate):
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Название категории не может быть пустым")
    try:
        with get_connection() as conn:
            cur = conn.execute("INSERT INTO categories(name) VALUES (?)", (name,))
            row = conn.execute("SELECT id, name FROM categories WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Категория с таким названием уже существует")

@app.get("/api/products", response_model=ProductPage, tags=["Товары"])
def list_products(
    category_id: Optional[int] = Query(None, gt=0),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    search: Optional[str] = Query(None, max_length=120),
    page: int = Query(1, ge=1),
    per_page: int = Query(8, ge=1, le=50),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "Минимальная цена не может быть больше максимальной")
    clauses, params = [], []
    if category_id is not None:
        clauses.append("p.category_id = ?"); params.append(category_id)
    if min_price is not None:
        clauses.append("p.price >= ?"); params.append(min_price)
    if max_price is not None:
        clauses.append("p.price <= ?"); params.append(max_price)
    if search and search.strip():
        clauses.append("LOWER(p.name) LIKE LOWER(?)"); params.append(f"%{search.strip()}%")
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_connection() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM products p {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(f"""
            SELECT p.id, p.category_id, c.name AS category_name, p.name,
                   p.price, p.stock, p.description
            FROM products p
            JOIN categories c ON c.id = p.category_id
            {where_sql}
            ORDER BY p.id DESC
            LIMIT ? OFFSET ?
        """, [*params, per_page, (page - 1) * per_page]).fetchall()
    return {"items": [dict(row) for row in rows], "total": total,
            "page": page, "per_page": per_page, "pages": math.ceil(total / per_page)}

@app.get("/api/products/{product_id}", response_model=ProductOut, tags=["Товары"])
def get_product(product_id: int):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT id, category_id, name, price, stock, description
            FROM products WHERE id = ?
        """, (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Товар не найден")
    return dict(row)

@app.post("/api/products", response_model=ProductOut, status_code=201, tags=["Товары"])
def create_product(payload: ProductCreate):
    if not category_exists(payload.category_id):
        raise HTTPException(400, "Указанная категория не существует")
    data = payload.model_dump()
    data["name"] = data["name"].strip()
    if not data["name"]:
        raise HTTPException(422, "Название товара не может быть пустым")
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO products(category_id, name, price, stock, description)
            VALUES (:category_id, :name, :price, :stock, :description)
        """, data)
        row = conn.execute("SELECT id, category_id, name, price, stock, description FROM products WHERE id = ?",
                           (cur.lastrowid,)).fetchone()
    return dict(row)

@app.put("/api/products/{product_id}", response_model=ProductOut, tags=["Товары"])
def update_product(product_id: int, payload: ProductUpdate):
    if not category_exists(payload.category_id):
        raise HTTPException(400, "Указанная категория не существует")
    data = payload.model_dump()
    data.update({"id": product_id, "name": data["name"].strip()})
    if not data["name"]:
        raise HTTPException(422, "Название товара не может быть пустым")
    with get_connection() as conn:
        cur = conn.execute("""
            UPDATE products SET category_id=:category_id, name=:name, price=:price,
                stock=:stock, description=:description WHERE id=:id
        """, data)
        if cur.rowcount == 0:
            raise HTTPException(404, "Товар не найден")
        row = conn.execute("SELECT id, category_id, name, price, stock, description FROM products WHERE id = ?",
                           (product_id,)).fetchone()
    return dict(row)

@app.delete("/api/products/{product_id}", status_code=204, tags=["Товары"])
def delete_product(product_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Товар не найден")
    return None
