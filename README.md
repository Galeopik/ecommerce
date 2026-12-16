# Ecommerce API

Асинхронный REST API интернет-магазина на FastAPI. Сервис поддерживает регистрацию пользователей, каталог товаров и категорий, корзину, заказы, отзывы и оплату через ЮKassa. Данные хранятся в PostgreSQL, миграции управляются Alembic.

## Возможности

- регистрация покупателей и продавцов, вход по JWT и обновление токенов;
- каталог с категориями, фильтрацией, пагинацией и полнотекстовым поиском;
- создание и редактирование товаров продавцами, включая загрузку изображений;
- корзина и оформление заказа с созданием платежа в ЮKassa;
- уведомления ЮKassa об успешной или отменённой оплате;
- отзывы покупателей и автоматический пересчёт рейтинга товаров;
- миграции базы данных через Alembic;
- интерактивная документация OpenAPI через Swagger UI и ReDoc.

## Технологии

- [Python 3.12](https://www.python.org/);
- [FastAPI](https://fastapi.tiangolo.com/) и [Pydantic 2](https://docs.pydantic.dev/);
- [SQLAlchemy 2](https://www.sqlalchemy.org/) с асинхронным доступом к базе;
- [PostgreSQL](https://www.postgresql.org/) и [Alembic](https://alembic.sqlalchemy.org/);
- [PyJWT](https://pyjwt.readthedocs.io/) для JWT-аутентификации;
- [ЮKassa Python SDK](https://github.com/yoomoney/yookassa-sdk-python) для платежей;
- Docker и Docker Compose.

## Запуск через Docker Compose

Нужны Docker и Docker Compose. Compose поднимает приложение и PostgreSQL. До сборки образа создайте в корне проекта файл `.env`: Dockerfile включает этот файл в образ, а приложение читает из него настройки.

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=postgresql+asyncpg://ecommerce_user:password@db:5432/ecommerce_db
YOOKASSA_SHOP_ID=your-shop-id
YOOKASSA_SECRET_KEY=your-yookassa-secret-key
YOOKASSA_RETURN_URL=http://localhost:8000/
```

Параметры ЮKassa требуются для оформления заказа и создания платежа. Остальные части API можно использовать без них. `YOOKASSA_RETURN_URL` необязателен и по умолчанию равен `http://localhost:8000/`.

Соберите образы и запустите сервисы:

```bash
docker compose up --build -d
```

Выполните миграции:

```bash
docker compose exec web alembic upgrade head
```

Остановите сервисы:

```bash
docker compose down
```

PostgreSQL хранит данные в Docker volume `postgres_data`. Команда `docker compose down` сохраняет volume; чтобы удалить его вместе с данными, используйте `docker compose down -v`.

## Локальный запуск без Docker

Понадобятся Python 3.12 и PostgreSQL. Создайте базу и пользователя, затем добавьте в `.env` параметры подключения. Для локальной базы замените хост `db` на `localhost`:

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=postgresql+asyncpg://ecommerce_user:password@localhost:5432/ecommerce_db
YOOKASSA_SHOP_ID=your-shop-id
YOOKASSA_SECRET_KEY=your-yookassa-secret-key
YOOKASSA_RETURN_URL=http://localhost:8000/
```

Установите зависимости и запустите API:

```bash
python -m venv venv
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Файл `alembic.ini` содержит URL базы для Docker Compose (`db`). Для запуска миграций с локальной PostgreSQL укажите в `alembic.ini` тот же URL, что и в `DATABASE_URL`, но с хостом `localhost`, затем выполните:

```bash
alembic upgrade head
```

Запустите сервер:

```bash
uvicorn app.main:app --reload
```

По умолчанию API будет доступно на `http://127.0.0.1:8000`.

## Документация API

- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

## Основные маршруты

Маршруты не имеют общего префикса `/api`.

| Группа | Метод и путь | Назначение | Доступ |
|---|---|---|---|
| Пользователи | `POST /users/` | Регистрация покупателя или продавца | Публичный |
| Пользователи | `POST /users/token` | Вход и получение пары токенов | Публичный |
| Пользователи | `POST /users/refresh_token` | Обновление refresh-токена | Публичный, нужен refresh-токен в теле запроса |
| Пользователи | `POST /users/new_access_token` | Получение нового access-токена | Публичный, нужен refresh-токен в теле запроса |
| Категории | `GET /categories/` | Список активных категорий | Публичный |
| Категории | `POST /categories/` | Создание категории | Администратор |
| Категории | `PUT /categories/{category_id}` | Изменение категории | Администратор |
| Категории | `DELETE /categories/{category_id}` | Деактивация категории | Администратор |
| Товары | `GET /products/` | Каталог с фильтрами и пагинацией | Публичный |
| Товары | `POST /products/` | Создание товара | Продавец |
| Товары | `GET /products/category/{category_id}` | Товары категории | Публичный |
| Товары | `GET /products/{product_id}` | Карточка товара | Публичный |
| Товары | `PUT /products/{product_id}` | Изменение своего товара | Продавец |
| Товары | `DELETE /products/{product_id}` | Деактивация своего товара | Продавец |
| Отзывы | `GET /reviews/` | Список активных отзывов | Публичный |
| Отзывы | `POST /reviews/` | Создание отзыва и пересчёт рейтинга | Покупатель |
| Отзывы | `DELETE /reviews/{review_id}` | Деактивация своего отзыва | Автор отзыва или администратор |
| Корзина | `GET /cart/` | Просмотр своей корзины | Авторизованный пользователь |
| Корзина | `POST /cart/items` | Добавление товара | Авторизованный пользователь |
| Корзина | `PUT /cart/items/{product_id}` | Изменение количества товара | Авторизованный пользователь |
| Корзина | `DELETE /cart/items/{product_id}` | Удаление товара | Авторизованный пользователь |
| Корзина | `DELETE /cart/` | Очистка корзины | Авторизованный пользователь |
| Заказы | `POST /orders/checkout` | Оформление заказа и создание платежа | Авторизованный пользователь |
| Заказы | `GET /orders/` | Список своих заказов | Авторизованный пользователь |
| Заказы | `GET /orders/{order_id}` | Просмотр своего заказа | Авторизованный пользователь |
| Заказы | `GET /orders/{order_id}/status` | Статус своего заказа | Авторизованный пользователь |
| Платежи | `POST /payments/yookassa/webhook` | Уведомление о платеже от ЮKassa | Webhook с разрешённого IP |

Для входа передайте email в поле `username` и пароль в формате OAuth2 form data. В Swagger UI нажмите **Authorize** и укажите access-токен. При создании товара передаются поля формы и необязательное изображение `image` в формате JPG, PNG или WebP.

Список товаров поддерживает параметры `page`, `page_size`, `category_id`, `search`, `min_price`, `max_price`, `in_stock`, `seller_id`, `created_at` и `updated_at`.

## Структура проекта

```text
.
├── app/
│   ├── migrations/   # Миграции Alembic
│   ├── models/       # Модели SQLAlchemy
│   ├── routers/      # Маршруты API
│   ├── schemas/      # Схемы Pydantic
│   ├── auth.py       # JWT и проверка ролей
│   ├── database.py   # Подключение к базе данных
│   └── main.py       # Создание FastAPI-приложения
├── media/            # Загруженные изображения товаров
├── nginx/            # Конфигурация Nginx для production Compose
├── alembic.ini       # Настройки Alembic
├── docker-compose.yml
├── docker-compose.prod.yml
└── requirements.txt
```

## Профиль автора

- [GitHub — Galeopik](https://github.com/Galeopik)
- [Telegram](https://t.me/galeop)
