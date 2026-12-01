# Nord Store — каталог товаров

Учебный мини-проект лабораторной работы №8. Backend: FastAPI + SQLite. Frontend: HTML, CSS, JavaScript ES modules.

## Запуск (Windows / PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000. Интерактивная документация API: http://127.0.0.1:8000/docs.

При первом запуске автоматически создаются `shop.db`, таблицы и демонстрационные записи.

## Возможности

- CRUD товаров: создание, просмотр, редактирование и удаление.
- Категории товаров и связь внешним ключом.
- Фильтры по категории, минимальной/максимальной цене и поиск по названию.
- Пагинация, отображение остатка.
- Модальное окно с подробностями и форма редактирования.
- Имитация корзины с проверкой доступного остатка.
- Адаптивная сетка для мобильных и настольных экранов.
- Проверка отрицательных цен и остатков на клиенте и сервере.
- SQL-параметры вместо конкатенации пользовательского ввода.
- XSS-защита: пользовательские строки выводятся через `textContent` / `Option`, а не через `innerHTML`.

## Структура

```text
shop_catalog/
├── app/
│   ├── __init__.py
│   ├── database.py       # SQLite, схема и начальные данные
│   ├── main.py           # FastAPI endpoints
│   └── schemas.py        # Pydantic-схемы и валидация
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── js/
│       ├── api.js        # HTTP-клиент
│       └── app.js        # состояние и интерфейс
├── tests/
│   └── test_api.py
├── requirements.txt
└── README.md
```

## ER-диаграмма (текстом)

```text
CATEGORIES
-----------
id   PK, INTEGER
name UNIQUE, NOT NULL, VARCHAR(80)

       1
CATEGORIES ───────────< PRODUCTS
                         N
PRODUCTS
--------
id          PK, INTEGER
category_id FK -> categories.id, NOT NULL
name        NOT NULL, VARCHAR(120)
price       REAL, NOT NULL, CHECK price >= 0
stock       INTEGER, NOT NULL, CHECK stock >= 0
description TEXT, NOT NULL, DEFAULT ''

Связь: одна категория содержит много товаров (1:N).
Удаление категории с товарами запрещено ограничением ON DELETE RESTRICT.
```

## Документация API

Базовый адрес: `/api`. Формат данных: JSON.

| Метод | URL | Назначение |
|---|---|---|
| GET | `/api/categories` | Получить категории |
| POST | `/api/categories` | Создать категорию: `{"name":"Аудио"}` |
| GET | `/api/products` | Список, фильтры и пагинация |
| GET | `/api/products/{id}` | Получить товар |
| POST | `/api/products` | Создать товар |
| PUT | `/api/products/{id}` | Полностью обновить товар |
| DELETE | `/api/products/{id}` | Удалить товар |

### Параметры GET /api/products

- `category_id` — идентификатор категории.
- `min_price`, `max_price` — границы цены включительно.
- `search` — подстрока названия.
- `page` — номер страницы, начиная с 1.
- `per_page` — размер страницы от 1 до 50.

Пример: `/api/products?category_id=1&min_price=1000&max_price=50000&search=nova&page=1&per_page=8`.

Ответ списка содержит `items`, `total`, `page`, `per_page`, `pages`. Ошибки возвращаются стандартным FastAPI JSON с полем `detail`. Основные коды: 200, 201, 204, 400, 404, 409, 422.

### Пример создания товара

```json
{
  "category_id": 1,
  "name": "Наушники Nord",
  "price": 5990,
  "stock": 15,
  "description": "Беспроводные наушники"
}
```

## Тестирование

```powershell
pytest -q
```

Тест проверяет CRUD, отрицательную цену, отрицательный остаток и граничные значения `price=0`, `stock=0`.

## Ревью качества

- Семантические `header`, `main`, `aside`, `section`, `article`, `nav`, `dialog`.
- Подписи `label`, `aria-label`, `aria-live`, `role=alert`.
- SQL-запросы параметризованы; фильтры собираются из фиксированных SQL-фрагментов.
- В выборке списка используется `JOIN categories`, фильтрация — `WHERE`, пагинация — `LIMIT/OFFSET`.
- Нет вывода пользовательского контента через `innerHTML`.
- Валидация продублирована в браузере и API; серверная проверка является обязательной.
- Индексы добавлены для `category_id` и `price`.
- JS разделён на HTTP-клиент и UI-модуль.

Ограничение учебной версии: корзина хранится в памяти браузера и не оформляет настоящий заказ; авторизация и роли администратора не реализованы.
